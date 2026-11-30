"""App FastAPI del sumiller de Envero."""

from __future__ import annotations

import logging
import math
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from .assistant import Assistant, AssistantError
from .catalog import Catalog, SortOption
from .config import Settings, get_settings
from .ratelimit import SlidingWindowRateLimiter
from .schemas import (
    ChatRequest,
    ChatResponse,
    Filters,
    PageDetail,
    PageSummary,
    WineCard,
    WineDetail,
)

log = logging.getLogger("sommelier_api")


def create_app(
    settings: Settings | None = None,
    catalog: Catalog | None = None,
    assistant: Assistant | None = None,
) -> FastAPI:
    settings = settings or get_settings()
    logging.basicConfig(
        level=settings.log_level.upper(),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        if app.state.catalog is None:
            app.state.catalog = Catalog.load(settings.kb_dir)
        if app.state.assistant is None:
            app.state.assistant = Assistant(settings, app.state.catalog)
        if not settings.assistant_configured:
            log.warning(
                "KNOWLEDGE_BASE_ID o GENERATION_MODEL_ARN no definidos: /api/chat responderá 503."
            )
        yield

    docs_enabled = settings.enable_docs
    app = FastAPI(
        title="Envero · API del sumiller",
        version="0.1.0",
        lifespan=lifespan,
        docs_url="/api/docs" if docs_enabled else None,
        redoc_url=None,
        openapi_url="/api/openapi.json" if docs_enabled else None,
    )
    app.state.settings = settings
    app.state.catalog = catalog
    app.state.assistant = assistant
    app.state.rate_limiter = SlidingWindowRateLimiter(settings.chat_rate_limit_per_minute, 60)

    @app.exception_handler(RequestValidationError)
    async def validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
        # Mensaje en español apto para mostrarlo tal cual en el chat.
        message = "La petición no es válida."
        for error in exc.errors():
            if error.get("type") == "value_error":
                message = str(error.get("ctx", {}).get("error", message))
                break
        return JSONResponse(status_code=422, content={"detail": message})

    def get_catalog(request: Request) -> Catalog:
        return request.app.state.catalog

    @app.get("/api/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/api/filters", response_model=Filters)
    def filters(request: Request) -> Filters:
        return get_catalog(request).filters()

    @app.get("/api/wines", response_model=list[WineCard])
    def wines(
        request: Request,
        type: str | None = None,
        do: str | None = None,
        grape: str | None = None,
        min_price: float | None = Query(default=None, ge=0),
        max_price: float | None = Query(default=None, ge=0),
        q: str | None = Query(default=None, max_length=100),
        sort: SortOption = "relevance",
    ) -> list[WineCard]:
        return get_catalog(request).search_wines(
            type=type,
            do=do,
            grape=grape,
            min_price=min_price,
            max_price=max_price,
            q=q,
            sort=sort,
        )

    @app.get("/api/wines/{wine_id}", response_model=WineDetail)
    def wine(request: Request, wine_id: str) -> WineDetail:
        catalog = get_catalog(request)
        doc = catalog.get_wine(wine_id)
        if doc is None:
            raise HTTPException(status_code=404, detail="Ese vino no está en nuestro catálogo.")
        return catalog.wine_detail(doc)

    @app.get("/api/guides", response_model=list[PageSummary])
    def guides(request: Request) -> list[PageSummary]:
        return get_catalog(request).pages()

    @app.get("/api/guides/{page_id}", response_model=PageDetail)
    def guide(request: Request, page_id: str) -> PageDetail:
        page = get_catalog(request).get_page(page_id)
        if page is None:
            raise HTTPException(status_code=404, detail="No encontramos esa página.")
        return page

    @app.post("/api/chat", response_model=ChatResponse)
    async def chat(request: Request, body: ChatRequest) -> ChatResponse | JSONResponse:
        client_ip = request.headers.get("x-real-ip") or (
            request.client.host if request.client else "desconocida"
        )
        retry_after = request.app.state.rate_limiter.check(client_ip)
        if retry_after is not None:
            return JSONResponse(
                status_code=429,
                headers={"Retry-After": str(math.ceil(retry_after))},
                content={
                    "detail": "Has hecho muchas preguntas seguidas. "
                    "Espera un minuto y vuelve a intentarlo."
                },
            )
        assistant: Assistant = request.app.state.assistant
        try:
            # boto3 es síncrono: se ejecuta en un hilo para no bloquear el event loop.
            return await run_in_threadpool(assistant.ask, body.message, body.wine_id)
        except AssistantError as exc:
            return JSONResponse(status_code=exc.status_code, content={"detail": exc.public_message})

    return app


app = create_app()
