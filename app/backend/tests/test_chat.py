import logging

from botocore.stub import ANY

from sommelier_api.assistant import SYSTEM_PROMPT, UNAVAILABLE_MESSAGE, split_sources

WINE_FILTER = {"equals": {"key": "doc_type", "value": "wine"}}


def _result(doc_id=None, uri=None, text="..."):
    result = {"content": {"text": text}, "metadata": {}}
    if doc_id:
        result["metadata"]["doc_id"] = doc_id
    if uri:
        result["location"] = {"type": "S3", "s3Location": {"uri": uri}}
    return result


def _retrieve_params(query=ANY, only_wines=False):
    search = {"numberOfResults": 5}
    if only_wines:
        search["filter"] = WINE_FILTER
    return {
        "knowledgeBaseId": "KBTEST1234",
        "retrievalQuery": {"text": query},
        "retrievalConfiguration": {"vectorSearchConfiguration": search},
    }


def _stub_retrieve(stubber, wines=(), general=(), query=ANY):
    """Las dos búsquedas, en orden: solo vinos y todo el contenido."""
    stubber.add_response(
        "retrieve", {"retrievalResults": list(wines)}, _retrieve_params(query, only_wines=True)
    )
    stubber.add_response("retrieve", {"retrievalResults": list(general)}, _retrieve_params(query))


def _stub_converse(stubber, text, messages=ANY):
    stubber.add_response(
        "converse",
        {
            "output": {"message": {"role": "assistant", "content": [{"text": text}]}},
            "stopReason": "end_turn",
            "usage": {"inputTokens": 1, "outputTokens": 1, "totalTokens": 2},
            "metrics": {"latencyMs": 1},
        },
        {
            "modelId": ANY,
            "system": [{"text": SYSTEM_PROMPT}],
            "messages": messages,
            "inferenceConfig": {"temperature": 0.2, "maxTokens": 700},
        },
    )


# --- validaciones -------------------------------------------------------------


def test_rejects_empty_message(make_client):
    response = make_client().post("/api/chat", json={"message": "   "})
    assert response.status_code == 422
    assert response.json()["detail"] == "Escribe una pregunta para el sumiller."


def test_rejects_too_long_message(make_client):
    response = make_client().post("/api/chat", json={"message": "a" * 501})
    assert response.status_code == 422
    assert "demasiado larga" in response.json()["detail"]


def test_rejects_missing_message(make_client):
    response = make_client().post("/api/chat", json={})
    assert response.status_code == 422


def test_not_configured_returns_503(make_client, settings):
    client = make_client(settings.model_copy(update={"knowledge_base_id": None}))
    response = client.post("/api/chat", json={"message": "Hola"})
    assert response.status_code == 503
    assert "no está configurado" in response.json()["detail"]


# --- rate limit ---------------------------------------------------------------


def test_eleventh_message_in_a_minute_gets_429(make_client, settings):
    client = make_client(settings.model_copy(update={"knowledge_base_id": None}))
    headers = {"X-Real-IP": "203.0.113.7"}
    for _ in range(10):
        assert (
            client.post("/api/chat", json={"message": "Hola"}, headers=headers).status_code == 503
        )
    response = client.post("/api/chat", json={"message": "Hola"}, headers=headers)
    assert response.status_code == 429
    assert "Espera un minuto" in response.json()["detail"]
    assert int(response.headers["Retry-After"]) > 0
    # Otra IP no se ve afectada.
    other = client.post("/api/chat", json={"message": "Hola"}, headers={"X-Real-IP": "203.0.113.8"})
    assert other.status_code == 503


def test_rate_limiter_window_slides():
    from sommelier_api.ratelimit import SlidingWindowRateLimiter

    now = [0.0]
    limiter = SlidingWindowRateLimiter(2, 60, clock=lambda: now[0])
    assert limiter.check("ip") is None
    assert limiter.check("ip") is None
    assert limiter.check("ip") == 60
    now[0] = 61
    assert limiter.check("ip") is None


# --- respuesta y fuentes ---------------------------------------------------------


def test_maps_sources_and_wines(make_client, bedrock_client, llm_client):
    kb, kb_stub = bedrock_client
    llm, llm_stub = llm_client
    question = "Arroz con bogavante para cuatro, menos de 25 €"
    _stub_retrieve(
        kb_stub,
        wines=[_result("piedramar-2025"), _result("seixo-godello-2024")],
        general=[
            _result("maridaje-arroces-y-marisco"),
            _result("piedramar-2025"),  # duplicado
            _result("id-desconocido"),
            _result(uri="s3://bucket/store/envios.md"),
        ],
        query=question,
    )
    _stub_converse(
        llm_stub,
        "Te propongo **Piedramar 2025** (14,50 €) y **Seixo Godello 2024** (16,50 €).\n"
        "FUENTES: maridaje-arroces-y-marisco, piedramar-2025, inventado-por-el-modelo",
    )
    response = make_client(bedrock=kb, llm=llm).post("/api/chat", json={"message": question})
    assert response.status_code == 200
    data = response.json()
    assert data["answer"] == (
        "Te propongo **Piedramar 2025** (14,50 €) y **Seixo Godello 2024** (16,50 €)."
    )
    # Primero los citados (se ignoran los ids que el modelo no recibió), luego los vinos nombrados.
    assert [s["doc_id"] for s in data["sources"]] == [
        "maridaje-arroces-y-marisco",
        "piedramar-2025",
        "seixo-godello-2024",
    ]
    assert data["sources"][0] == {
        "doc_id": "maridaje-arroces-y-marisco",
        "doc_type": "guide",
        "title": "Maridaje: arroces y marisco",
    }
    assert [w["id"] for w in data["wines"]] == ["piedramar-2025", "seixo-godello-2024"]
    assert data["wines"][0]["price_eur"] == 14.5


def test_prompt_lists_documents_with_catalog_prices(catalog, settings):
    from sommelier_api.assistant import Assistant

    a = Assistant(settings, catalog)
    docs = [(catalog.get("piedramar-2025"), "texto indexado"), (catalog.get("envios"), "envíos")]
    prompt = a.build_prompt("¿Qué tal?", docs, None)
    assert '<documento id="piedramar-2025" tipo="vino">\nPrecio: 14,50 €' in prompt
    assert '<documento id="envios" tipo="tienda">' in prompt
    assert prompt.endswith("Pregunta del cliente:\n¿Qué tal?")
    request = a.converse_request(prompt)
    assert request["modelId"] == settings.generation_model_arn
    assert request["system"] == [{"text": SYSTEM_PROMPT}]
    assert request["inferenceConfig"] == {"temperature": 0.2, "maxTokens": 700}


def test_first_search_is_filtered_to_wines(catalog, settings):
    from sommelier_api.assistant import Assistant

    a = Assistant(settings, catalog)
    assert a.retrieve_request("x", only_wines=True) == _retrieve_params("x", only_wines=True)
    assert a.retrieve_request("x", only_wines=False) == _retrieve_params("x")


class _PromptContains:
    """Comparador para el Stubber: el prompt enviado contiene todos los fragmentos."""

    def __init__(self, *fragments):
        self.fragments = fragments

    def __eq__(self, messages):
        text = messages[0]["content"][0]["text"]
        return all(f in text for f in self.fragments)


def test_wine_id_adds_the_wine_and_context(make_client, bedrock_client, llm_client):
    kb, kb_stub = bedrock_client
    llm, llm_stub = llm_client
    _stub_retrieve(kb_stub, query="¿Con qué lo acompaño?")
    _stub_converse(
        llm_stub,
        "Con un lechazo asado.\nFUENTES: mirandilla-crianza-2022",
        _PromptContains(
            '<documento id="mirandilla-crianza-2022" tipo="vino">',
            "El cliente está viendo la ficha del vino Mirandilla Crianza 2022",
        ),
    )
    response = make_client(bedrock=kb, llm=llm).post(
        "/api/chat",
        json={"message": "¿Con qué lo acompaño?", "wine_id": "mirandilla-crianza-2022"},
    )
    assert response.status_code == 200
    assert response.json()["wines"][0]["id"] == "mirandilla-crianza-2022"


def test_unknown_wine_id_is_ignored(make_client, bedrock_client, llm_client):
    kb, kb_stub = bedrock_client
    llm, llm_stub = llm_client
    _stub_retrieve(kb_stub, query="¿Qué me recomiendas?")
    _stub_converse(llm_stub, "Hola.\nFUENTES: ninguna")
    response = make_client(bedrock=kb, llm=llm).post(
        "/api/chat", json={"message": "¿Qué me recomiendas?", "wine_id": "no-existe"}
    )
    assert response.status_code == 200
    assert response.json() == {"answer": "Hola.", "sources": [], "wines": []}


def test_user_text_is_returned_as_is_never_executed(make_client, bedrock_client, llm_client):
    """La API no interpreta HTML: el escapado lo hace el frontend con textContent."""
    kb, kb_stub = bedrock_client
    llm, llm_stub = llm_client
    payload = "<img src=x onerror=alert(1)>"
    _stub_retrieve(kb_stub, query=payload)
    _stub_converse(llm_stub, "Respuesta")
    response = make_client(bedrock=kb, llm=llm).post("/api/chat", json={"message": payload})
    assert response.status_code == 200


def test_split_sources_inline_and_on_its_own_line():
    assert split_sources("Hola. FUENTES: envios, venta-responsable") == (
        "Hola.",
        ["envios", "venta-responsable"],
    )
    assert split_sources("Hola.\n**FUENTES:** ninguna") == ("Hola.", [])
    assert split_sources("Sin fuentes") == ("Sin fuentes", [])


# --- errores ---------------------------------------------------------------------


def test_access_denied_becomes_generic_502_with_log_hint(make_client, bedrock_client, caplog):
    kb, kb_stub = bedrock_client
    kb_stub.add_client_error(
        "retrieve",
        service_error_code="AccessDeniedException",
        service_message="User is not authorized",
        http_status_code=403,
    )
    with caplog.at_level(logging.ERROR):
        response = make_client(bedrock=kb).post("/api/chat", json={"message": "Hola"})
    assert response.status_code == 502
    assert response.json() == {"detail": UNAVAILABLE_MESSAGE}
    assert "AccessDeniedException" in caplog.text
    assert "app-runtime" in caplog.text  # pista útil
    assert "not authorized" not in response.text  # el detalle no llega al cliente


def test_resource_not_found_logs_hint(make_client, bedrock_client, llm_client, caplog):
    kb, kb_stub = bedrock_client
    llm, llm_stub = llm_client
    _stub_retrieve(kb_stub)
    llm_stub.add_client_error(
        "converse", service_error_code="ResourceNotFoundException", http_status_code=404
    )
    with caplog.at_level(logging.ERROR):
        response = make_client(bedrock=kb, llm=llm).post("/api/chat", json={"message": "Hola"})
    assert response.status_code == 502
    assert "GENERATION_MODEL_ARN" in caplog.text


def test_botocore_error_becomes_502(make_client):
    from botocore.exceptions import EndpointConnectionError

    class BrokenClient:
        def retrieve(self, **_):
            raise EndpointConnectionError(endpoint_url="https://bedrock-agent-runtime")

    response = make_client(bedrock=BrokenClient()).post("/api/chat", json={"message": "Hola"})
    assert response.status_code == 502
    assert response.json() == {"detail": UNAVAILABLE_MESSAGE}


def test_empty_answer_is_an_error_not_a_mock(make_client, bedrock_client, llm_client):
    kb, kb_stub = bedrock_client
    llm, llm_stub = llm_client
    _stub_retrieve(kb_stub)
    _stub_converse(llm_stub, "   \nFUENTES: ninguna")
    response = make_client(bedrock=kb, llm=llm).post("/api/chat", json={"message": "Hola"})
    assert response.status_code == 502
