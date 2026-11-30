"""Carga y consulta de knowledge-base/ (la única fuente de verdad).

Los documentos se leen una vez al arrancar y se guardan en memoria.
"""

from __future__ import annotations

import logging
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

import yaml

from .schemas import FacetCount, Filters, PageDetail, PageSummary, PriceRange, WineCard, WineDetail

log = logging.getLogger(__name__)

FRONT_MATTER = re.compile(r"\A---\s*\n(.*?)\n---\s*\n(.*)\Z", re.DOTALL)
FOLDERS = {"wines": "wine", "guides": "guide", "store": "store"}
TYPE_ORDER = ["tinto", "blanco", "rosado", "espumoso", "generoso", "dulce"]

SortOption = Literal["relevance", "price_asc", "price_desc"]


def normalize(text: str) -> str:
    """Minúsculas y sin tildes, para buscar sin distinguirlas."""
    decomposed = unicodedata.normalize("NFKD", text)
    return "".join(c for c in decomposed if not unicodedata.combining(c)).casefold()


@dataclass(frozen=True)
class Document:
    doc_id: str
    doc_type: str
    title: str
    meta: dict[str, Any]
    body: str


class Catalog:
    def __init__(self, documents: list[Document]):
        self._docs = {d.doc_id: d for d in documents}
        self._wines = sorted(
            (d for d in documents if d.doc_type == "wine"),
            key=lambda d: (_type_rank(d.meta["type"]), d.meta["price_eur"], d.title),
        )
        self._search_text = {
            d.doc_id: normalize(
                " ".join(
                    str(v)
                    for v in (
                        d.meta.get("name"),
                        d.meta.get("winery"),
                        d.meta.get("type"),
                        d.meta.get("do"),
                        d.meta.get("subzone") or "",
                        d.meta.get("aging"),
                        " ".join(d.meta.get("grapes", [])),
                        " ".join(d.meta.get("style_tags", [])),
                        " ".join(d.meta.get("pairing_tags", [])),
                    )
                )
            )
            for d in self._wines
        }

    # -- carga ---------------------------------------------------------------

    @classmethod
    def load(cls, kb_dir: Path) -> Catalog:
        documents: list[Document] = []
        for folder, doc_type in FOLDERS.items():
            for path in sorted((kb_dir / folder).glob("*.md")):
                try:
                    documents.append(_parse(path, doc_type))
                except (ValueError, KeyError, yaml.YAMLError) as exc:
                    log.warning("Documento ignorado %s: %s", path, exc)
        log.info(
            "Catálogo cargado desde %s: %d documentos (%d vinos)",
            kb_dir,
            len(documents),
            sum(1 for d in documents if d.doc_type == "wine"),
        )
        return cls(documents)

    # -- consultas -------------------------------------------------------------

    def get(self, doc_id: str) -> Document | None:
        return self._docs.get(doc_id)

    def get_wine(self, wine_id: str) -> Document | None:
        doc = self._docs.get(wine_id)
        return doc if doc and doc.doc_type == "wine" else None

    def wine_card(self, doc: Document) -> WineCard:
        return WineCard.model_validate(doc.meta)

    def wine_detail(self, doc: Document) -> WineDetail:
        return WineDetail.model_validate({**doc.meta, "body": doc.body})

    def search_wines(
        self,
        *,
        type: str | None = None,
        do: str | None = None,
        grape: str | None = None,
        min_price: float | None = None,
        max_price: float | None = None,
        q: str | None = None,
        sort: SortOption = "relevance",
    ) -> list[WineCard]:
        terms = normalize(q).split() if q else []
        results: list[tuple[int, Document]] = []
        for doc in self._wines:
            m = doc.meta
            if type and normalize(m["type"]) != normalize(type):
                continue
            if do and normalize(m["do"]) != normalize(do):
                continue
            if grape and normalize(grape) not in {normalize(g) for g in m["grapes"]}:
                continue
            if min_price is not None and m["price_eur"] < min_price:
                continue
            if max_price is not None and m["price_eur"] > max_price:
                continue
            score = 0
            if terms:
                haystack = self._search_text[doc.doc_id]
                if not all(t in haystack for t in terms):
                    continue
                name = normalize(m["name"])
                score = sum(3 if t in name else 1 for t in terms)
            results.append((score, doc))

        if sort == "price_asc":
            results.sort(key=lambda r: r[1].meta["price_eur"])
        elif sort == "price_desc":
            results.sort(key=lambda r: r[1].meta["price_eur"], reverse=True)
        elif terms:
            results.sort(key=lambda r: r[0], reverse=True)  # estable: conserva el orden base
        return [self.wine_card(doc) for _, doc in results]

    def filters(self) -> Filters:
        types = Counter(d.meta["type"] for d in self._wines)
        dos = Counter(d.meta["do"] for d in self._wines)
        grapes = Counter(g for d in self._wines for g in d.meta["grapes"])
        prices = [d.meta["price_eur"] for d in self._wines] or [0.0]
        return Filters(
            types=[FacetCount(value=t, count=types[t]) for t in sorted(types, key=_type_rank)],
            dos=[FacetCount(value=k, count=v) for k, v in sorted(dos.items(), key=_alpha)],
            grapes=[FacetCount(value=k, count=v) for k, v in sorted(grapes.items(), key=_alpha)],
            price=PriceRange(min=min(prices), max=max(prices)),
        )

    def pages(self) -> list[PageSummary]:
        pages = [d for d in self._docs.values() if d.doc_type in ("guide", "store")]
        pages.sort(key=lambda d: (d.doc_type, d.meta.get("category") or "", normalize(d.title)))
        return [_page_summary(d) for d in pages]

    def get_page(self, page_id: str) -> PageDetail | None:
        doc = self._docs.get(page_id)
        if not doc or doc.doc_type not in ("guide", "store"):
            return None
        return PageDetail(**_page_summary(doc).model_dump(), body=doc.body)


def _parse(path: Path, doc_type: str) -> Document:
    match = FRONT_MATTER.match(path.read_text(encoding="utf-8"))
    if not match:
        raise ValueError("sin front matter")
    meta = yaml.safe_load(match.group(1))
    if not isinstance(meta, dict) or meta.get("doc_type") != doc_type:
        raise ValueError(f"doc_type distinto de '{doc_type}'")
    title = meta["name"] if doc_type == "wine" else meta["title"]
    return Document(
        doc_id=str(meta["id"]),
        doc_type=doc_type,
        title=str(title),
        meta=meta,
        body=match.group(2).strip(),
    )


def _page_summary(doc: Document) -> PageSummary:
    return PageSummary(
        id=doc.doc_id,
        doc_type=doc.doc_type,
        title=doc.title,
        category=doc.meta.get("category"),
        do=doc.meta.get("do"),
        summary=str(doc.meta.get("summary", "")),
    )


def _type_rank(wine_type: str) -> int:
    return TYPE_ORDER.index(wine_type) if wine_type in TYPE_ORDER else len(TYPE_ORDER)


def _alpha(item: tuple[str, int]) -> str:
    return normalize(item[0])
