"""Modelos de entrada y salida de la API."""

from pydantic import BaseModel, field_validator

from .config import get_settings


class Bottle(BaseModel):
    glass: str
    capsule: str


class WineCard(BaseModel):
    id: str
    name: str
    winery: str
    type: str
    do: str
    subzone: str | None = None
    grapes: list[str]
    vintage: int | None
    aging: str
    price_eur: float
    volume_ml: int
    style_tags: list[str]
    bottle: Bottle


class WineDetail(WineCard):
    abv: float
    serving_temp: str
    pairing_tags: list[str]
    body: str


class PageSummary(BaseModel):
    id: str
    doc_type: str
    title: str
    category: str | None = None
    do: str | None = None
    summary: str


class PageDetail(PageSummary):
    body: str


class FacetCount(BaseModel):
    value: str
    count: int


class PriceRange(BaseModel):
    min: float
    max: float


class Filters(BaseModel):
    types: list[FacetCount]
    dos: list[FacetCount]
    grapes: list[FacetCount]
    price: PriceRange


class ChatRequest(BaseModel):
    message: str
    wine_id: str | None = None

    @field_validator("message")
    @classmethod
    def validate_message(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Escribe una pregunta para el sumiller.")
        limit = get_settings().chat_max_message_chars
        if len(value) > limit:
            raise ValueError(f"La pregunta es demasiado larga (máximo {limit} caracteres).")
        return value

    @field_validator("wine_id")
    @classmethod
    def normalize_wine_id(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        return value[:100] or None


class Source(BaseModel):
    doc_id: str
    doc_type: str
    title: str


class ChatResponse(BaseModel):
    answer: str
    sources: list[Source]
    wines: list[WineCard]
