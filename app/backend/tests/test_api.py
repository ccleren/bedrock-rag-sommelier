def test_health_has_no_internal_data(make_client):
    response = make_client().get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_docs_disabled_by_default(make_client):
    client = make_client()
    assert client.get("/api/docs").status_code == 404
    assert client.get("/api/openapi.json").status_code == 404


def test_docs_enabled_with_flag(make_client, settings):
    client = make_client(settings.model_copy(update={"enable_docs": True}))
    assert client.get("/api/openapi.json").status_code == 200


def test_no_cors_headers(make_client):
    response = make_client().get("/api/health", headers={"Origin": "https://evil.example"})
    assert "access-control-allow-origin" not in response.headers


def test_filters_endpoint(make_client):
    data = make_client().get("/api/filters").json()
    assert {"types", "dos", "grapes", "price"} <= data.keys()
    assert data["types"][0] == {"value": "tinto", "count": 9}


def test_wines_endpoint_filters_and_card_fields(make_client):
    wines = make_client().get("/api/wines", params={"type": "espumoso", "sort": "price_asc"}).json()
    assert [w["id"] for w in wines] == [
        "alzina-brut",
        "vidalo-reserva-brut-nature-2022",
        "alzina-gran-reserva-2019",
    ]
    card = wines[0]
    assert card["bottle"] == {"glass": "#2f4a32", "capsule": "#d4b05a"}
    assert "body" not in card


def test_wines_endpoint_rejects_bad_sort(make_client):
    response = make_client().get("/api/wines", params={"sort": "random"})
    assert response.status_code == 422


def test_wine_detail_endpoint(make_client):
    client = make_client()
    detail = client.get("/api/wines/piedramar-2025").json()
    assert detail["name"] == "Piedramar 2025"
    assert detail["serving_temp"] == "8–10 °C"
    assert client.get("/api/wines/no-existe").status_code == 404


def test_guides_endpoints(make_client):
    client = make_client()
    pages = client.get("/api/guides").json()
    assert {p["doc_type"] for p in pages} == {"guide", "store"}
    page = client.get("/api/guides/envios").json()
    assert page["title"].startswith("Envíos")
    assert "Canarias" in page["body"]
    assert client.get("/api/guides/piedramar-2025").status_code == 404
