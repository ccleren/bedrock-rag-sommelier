import logging

from botocore.stub import ANY

from sommelier_api.assistant import PROMPT_TEMPLATE, UNAVAILABLE_MESSAGE


def _ref(doc_id=None, uri=None):
    ref = {"content": {"text": "..."}, "metadata": {}}
    if doc_id:
        ref["metadata"]["doc_id"] = doc_id
    if uri:
        ref["location"] = {"type": "S3", "s3Location": {"uri": uri}}
    return ref


def _response(text, *ref_groups):
    return {
        "output": {"text": text},
        "citations": [
            {
                "generatedResponsePart": {"textResponsePart": {"text": text}},
                "retrievedReferences": list(refs),
            }
            for refs in ref_groups
        ],
        "sessionId": "test-session",
    }


def _expected_params(text=ANY):
    return {
        "input": {"text": text},
        "retrieveAndGenerateConfiguration": ANY,
    }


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


# --- respuesta y citas ----------------------------------------------------------


def test_maps_citations_to_sources_and_wines(make_client, bedrock_client):
    client, stubber = bedrock_client
    stubber.add_response(
        "retrieve_and_generate",
        _response(
            "Te propongo **Piedramar 2025** (14,50 €)…",
            [_ref("piedramar-2025"), _ref("maridaje-arroces-y-marisco")],
            [_ref("piedramar-2025"), _ref("seixo-godello-2024")],  # duplicado
            [_ref("id-desconocido"), _ref(uri="s3://bucket/store/envios.md")],
        ),
        _expected_params(),
    )
    response = make_client(bedrock=client).post(
        "/api/chat", json={"message": "Arroz con bogavante para cuatro, menos de 25 €"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["answer"].startswith("Te propongo")
    assert [s["doc_id"] for s in data["sources"]] == [
        "piedramar-2025",
        "maridaje-arroces-y-marisco",
        "seixo-godello-2024",
        "envios",
    ]
    assert data["sources"][1] == {
        "doc_id": "maridaje-arroces-y-marisco",
        "doc_type": "guide",
        "title": "Maridaje: arroces y marisco",
    }
    assert [w["id"] for w in data["wines"]] == ["piedramar-2025", "seixo-godello-2024"]
    assert data["wines"][0]["price_eur"] == 14.5


def test_request_uses_custom_prompt_and_settings(catalog, settings):
    from sommelier_api.assistant import Assistant

    request = Assistant(settings, catalog).request("¿Qué tal?")
    kb = request["retrieveAndGenerateConfiguration"]["knowledgeBaseConfiguration"]
    assert request["retrieveAndGenerateConfiguration"]["type"] == "KNOWLEDGE_BASE"
    assert kb["knowledgeBaseId"] == "KBTEST1234"
    assert kb["modelArn"] == settings.generation_model_arn
    assert kb["retrievalConfiguration"]["vectorSearchConfiguration"]["numberOfResults"] == 6
    gen = kb["generationConfiguration"]
    assert gen["promptTemplate"]["textPromptTemplate"] == PROMPT_TEMPLATE
    assert gen["inferenceConfig"]["textInferenceConfig"] == {"temperature": 0.3, "maxTokens": 700}
    for placeholder in ("$search_results$", "$output_format_instructions$", "$query$"):
        assert placeholder in PROMPT_TEMPLATE


def test_wine_id_adds_context_to_message(make_client, bedrock_client):
    client, stubber = bedrock_client
    expected = (
        "El cliente está viendo el vino Mirandilla Crianza 2022 (mirandilla-crianza-2022)."
        "\n\n¿Con qué lo acompaño?"
    )
    stubber.add_response(
        "retrieve_and_generate",
        _response("Con un lechazo asado.", [_ref("mirandilla-crianza-2022")]),
        _expected_params(expected),
    )
    response = make_client(bedrock=client).post(
        "/api/chat",
        json={"message": "¿Con qué lo acompaño?", "wine_id": "mirandilla-crianza-2022"},
    )
    assert response.status_code == 200
    assert response.json()["wines"][0]["id"] == "mirandilla-crianza-2022"


def test_unknown_wine_id_is_ignored(make_client, bedrock_client):
    client, stubber = bedrock_client
    stubber.add_response(
        "retrieve_and_generate", _response("Hola."), _expected_params("¿Qué me recomiendas?")
    )
    response = make_client(bedrock=client).post(
        "/api/chat", json={"message": "¿Qué me recomiendas?", "wine_id": "no-existe"}
    )
    assert response.status_code == 200
    assert response.json() == {"answer": "Hola.", "sources": [], "wines": []}


def test_user_text_is_returned_as_is_never_executed(make_client, bedrock_client):
    """La API no interpreta HTML: el escapado lo hace el frontend con textContent."""
    client, stubber = bedrock_client
    payload = "<img src=x onerror=alert(1)>"
    stubber.add_response("retrieve_and_generate", _response("Respuesta"), _expected_params(payload))
    response = make_client(bedrock=client).post("/api/chat", json={"message": payload})
    assert response.status_code == 200


# --- errores ---------------------------------------------------------------------


def test_access_denied_becomes_generic_502_with_log_hint(make_client, bedrock_client, caplog):
    client, stubber = bedrock_client
    stubber.add_client_error(
        "retrieve_and_generate",
        service_error_code="AccessDeniedException",
        service_message="User is not authorized",
        http_status_code=403,
    )
    with caplog.at_level(logging.ERROR):
        response = make_client(bedrock=client).post("/api/chat", json={"message": "Hola"})
    assert response.status_code == 502
    assert response.json() == {"detail": UNAVAILABLE_MESSAGE}
    assert "AccessDeniedException" in caplog.text
    assert "app-runtime" in caplog.text  # pista útil
    assert "not authorized" not in response.text  # el detalle no llega al cliente


def test_resource_not_found_logs_hint(make_client, bedrock_client, caplog):
    client, stubber = bedrock_client
    stubber.add_client_error(
        "retrieve_and_generate",
        service_error_code="ResourceNotFoundException",
        http_status_code=404,
    )
    with caplog.at_level(logging.ERROR):
        response = make_client(bedrock=client).post("/api/chat", json={"message": "Hola"})
    assert response.status_code == 502
    assert "KNOWLEDGE_BASE_ID" in caplog.text


def test_botocore_error_becomes_502(make_client, catalog, settings):
    from botocore.exceptions import EndpointConnectionError

    class BrokenClient:
        def retrieve_and_generate(self, **_):
            raise EndpointConnectionError(endpoint_url="https://bedrock-agent-runtime")

    response = make_client(bedrock=BrokenClient()).post("/api/chat", json={"message": "Hola"})
    assert response.status_code == 502
    assert response.json() == {"detail": UNAVAILABLE_MESSAGE}


def test_empty_answer_is_an_error_not_a_mock(make_client, bedrock_client):
    client, stubber = bedrock_client
    stubber.add_response("retrieve_and_generate", _response("   "), _expected_params())
    response = make_client(bedrock=client).post("/api/chat", json={"message": "Hola"})
    assert response.status_code == 502
