# syntax=docker/dockerfile:1

# --- Etapa de construcción: dependencias en un virtualenv aislado -------------
FROM python:3.12-slim AS builder

ENV PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /build
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

COPY requirements.txt ./
RUN pip install -r requirements.txt

COPY pyproject.toml ./
COPY src ./src
RUN pip install --no-deps .

# --- Imagen final: sin herramientas de compilación, usuario no root ----------
FROM python:3.12-slim

# UID del usuario de la app: por defecto 1000, que suele coincidir con el del host
# en Linux y permite leer ~/.aws montado en solo lectura.
ARG APP_UID=1000

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH" \
    KB_DIR=/app/knowledge-base

RUN groupadd --system --gid "${APP_UID}" app \
    && useradd --system --uid "${APP_UID}" --gid app --home-dir /home/app --create-home app

COPY --from=builder /opt/venv /opt/venv

WORKDIR /app
USER ${APP_UID}

EXPOSE 8000

HEALTHCHECK --interval=15s --timeout=3s --start-period=10s --retries=3 \
    CMD ["python", "-c", "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=2).status == 200 else 1)"]

CMD ["uvicorn", "sommelier_api.main:app", "--host", "0.0.0.0", "--port", "8000"]
