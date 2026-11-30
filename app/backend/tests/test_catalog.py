from sommelier_api.catalog import normalize


def test_loads_whole_knowledge_base(catalog):
    filters = catalog.filters()
    assert sum(t.count for t in filters.types) == 24
    assert [t.value for t in filters.types] == [
        "tinto",
        "blanco",
        "rosado",
        "espumoso",
        "generoso",
        "dulce",
    ]
    assert len(filters.dos) >= 12
    assert filters.price.min > 0
    assert filters.price.max <= 45
    assert len(catalog.pages()) == 38  # 31 guías + 7 páginas de tienda


def test_normalize_removes_accents_and_case():
    assert normalize("Rías BAIXAS Gewürztraminer") == "rias baixas gewurztraminer"


def test_filter_by_type_do_and_grape(catalog):
    blancos = catalog.search_wines(type="blanco")
    assert len(blancos) == 6
    assert all(w.type == "blanco" for w in blancos)

    rioja = catalog.search_wines(do="Rioja")
    assert {w.id for w in rioja} >= {"penalcuervo-reserva-2019", "cerro-del-alcotan-crianza-2022"}

    albarino = catalog.search_wines(grape="albarino")  # sin tilde
    assert [w.id for w in albarino] == ["piedramar-2025"]


def test_filter_by_price_range(catalog):
    wines = catalog.search_wines(min_price=10, max_price=15)
    assert wines
    assert all(10 <= w.price_eur <= 15 for w in wines)


def test_search_ignores_accents_and_case(catalog):
    assert [w.id for w in catalog.search_wines(q="RIAS baixas")] == ["piedramar-2025"]
    assert "penamediana-gewurztraminer-2025" in {
        w.id for w in catalog.search_wines(q="gewurztraminer")
    }
    assert "corza-mencia-2024" in {w.id for w in catalog.search_wines(q="Mencía")}
    assert catalog.search_wines(q="vino que no existe xyz") == []


def test_search_by_pairing_tag(catalog):
    ids = {w.id for w in catalog.search_wines(q="marisco")}
    assert "piedramar-2025" in ids


def test_sort_by_price(catalog):
    asc = [w.price_eur for w in catalog.search_wines(sort="price_asc")]
    desc = [w.price_eur for w in catalog.search_wines(sort="price_desc")]
    assert asc == sorted(asc)
    assert desc == sorted(desc, reverse=True)


def test_relevance_prefers_name_matches(catalog):
    results = catalog.search_wines(q="esparto")
    assert {w.id for w in results[:2]} == {"esparto-monastrell-2023", "esparto-rosado-2025"}


def test_wine_detail_and_unknown(catalog):
    doc = catalog.get_wine("piedramar-2025")
    detail = catalog.wine_detail(doc)
    assert detail.bottle.glass.startswith("#")
    assert "## Nota de cata" in detail.body
    assert catalog.get_wine("no-existe") is None
    assert catalog.get_wine("do-rioja") is None  # una guía no es un vino
