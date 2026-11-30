# Arquitectura

Envero tiene dos mitades:

- **La aplicación**, que se ejecuta en local con `docker compose`: un frontend estático servido por nginx y una API FastAPI.
- **La parte de IA**, en AWS (`eu-west-1`) y creada con Terraform: un bucket de documentos en S3, una Knowledge Base de Bedrock y el almacén vectorial en S3 Vectors.

```mermaid
flowchart LR
  subgraph local["Local · docker compose"]
    browser["Navegador"] -->|":8080"| nginx["frontend<br/>nginx (no root)"]
    nginx -->|"/api/* (red interna)"| api["backend<br/>FastAPI (no root)"]
    kbfiles[("knowledge-base/*.md<br/>montado :ro")] --> api
    awscfg[("~/.aws<br/>montado :ro")] -.->|"perfil envero-app"| api
  end

  subgraph aws["AWS · eu-west-1 · Terraform"]
    sts["STS<br/>AssumeRole app-runtime"]
    rag["Bedrock<br/>RetrieveAndGenerate"]
    kb["Knowledge Base"]
    emb["Titan Text<br/>Embeddings V2"]
    vec[("S3 Vectors<br/>bucket + índice")]
    llm["Nova Lite<br/>inference profile EU"]
    docs[("S3<br/>bucket de documentos")]
  end

  api --> sts
  api --> rag
  rag --> kb
  kb --> emb
  kb --> vec
  rag --> llm
  docs -.->|"ingesta"| kb
```

## Flujo de una pregunta

```mermaid
sequenceDiagram
  autonumber
  participant U as Navegador
  participant N as nginx
  participant A as FastAPI
  participant B as Bedrock (RetrieveAndGenerate)
  participant V as S3 Vectors
  participant M as Nova Lite (perfil EU)

  U->>N: POST /api/chat {message, wine_id}
  N->>A: proxy + X-Real-IP
  A->>A: validación (Pydantic) y rate limit por IP
  A->>A: contexto de la ficha si llega wine_id
  A->>B: retrieve_and_generate (KB, modelo, prompt propio)
  B->>B: embedding de la pregunta (Titan V2)
  B->>V: búsqueda vectorial (6 fragmentos)
  V-->>B: fragmentos + metadatos (doc_id)
  B->>M: prompt del sumiller + resultados
  M-->>B: respuesta
  B-->>A: texto + citas (retrievedReferences)
  A->>A: doc_id → fuentes y tarjetas de vino
  A-->>N: {answer, sources, wines}
  N-->>U: JSON
  U->>U: render con nodos DOM (sin innerHTML)
```

1. **Frontend**: el panel del sumiller envía la pregunta a `/api/chat`, en el mismo origen. Si la pregunta se hace desde una ficha, añade el `wine_id`.
2. **nginx**: hace de proxy al backend por la red interna de Docker. Fija `X-Real-IP` con la IP real del cliente y limita el cuerpo a 16 KB.
3. **FastAPI**:
   - valida el mensaje (no vacío y como mucho 500 caracteres) y aplica un *rate limit* de 10 peticiones por minuto e IP;
   - si llega `wine_id`, añade al mensaje el contexto «El cliente está viendo el vino…».
4. **RetrieveAndGenerate**: Bedrock calcula el embedding de la pregunta con Titan Text Embeddings V2 y recupera de S3 Vectors los 6 fragmentos más cercanos. Después genera la respuesta con Nova Lite usando la plantilla de prompt propia del sumiller, que está en `assistant.py`.
5. **Citas**: cada fragmento citado trae en sus metadatos el `doc_id` del documento de origen. El backend lo busca en el catálogo cargado en memoria y construye:
   - `sources`: los documentos citados, sin duplicados y en orden de aparición;
   - `wines`: los vinos citados, como tarjetas.
6. **Errores**: un fallo de Bedrock se registra en el log con una pista útil y se devuelve un 502 genérico. Nunca hay respuestas simuladas.

Los permisos los da el rol `app-runtime`, que el backend asume con el perfil `envero-app`:
- `RetrieveAndGenerate`;
- `Retrieve`, solo sobre la Knowledge Base;
- `InvokeModel` sobre el *inference profile* y, solo a través de ese perfil, sobre el modelo Nova Lite en las regiones europeas a las que enruta.

## Flujo de ingesta

```mermaid
flowchart LR
  md["knowledge-base/**/*.md"] --> val["validate-kb.py<br/>valida y genera *.metadata.json"]
  val --> sync["aws s3 sync --delete<br/>wines/ guides/ store/"]
  sync --> s3[("Bucket de documentos")]
  s3 --> job["StartIngestionJob"]
  job --> chunk["Chunking fijo<br/>400 tokens · 15 %"]
  chunk --> emb["Titan V2<br/>1024 dims"]
  emb --> vec[("Índice S3 Vectors")]
```

- Lo ejecuta `scripts/sync-kb.sh`, en local o desde el workflow `kb-sync.yml` cuando cambia `knowledge-base/` en `main`.
- El script espera a que el *ingestion job* termine en `COMPLETE` o `FAILED` y muestra las estadísticas.
- Terraform no lanza la ingesta: solo crea los recursos.
- El índice declara `AMAZON_BEDROCK_TEXT` y `AMAZON_BEDROCK_METADATA` como metadatos **no filtrables**. Sin ellos, la ingesta falla, porque el texto de cada fragmento supera el límite de 2 KB de los metadatos filtrables.

## Una sola fuente de verdad

Las fichas, guías y políticas viven solo en `knowledge-base/`:
- el backend las lee al arrancar para el catálogo, los filtros, las fichas y las páginas;
- esos mismos ficheros son los que indexa la Knowledge Base.

Así no hay datos duplicados en el código, y añadir un vino consiste en añadir un fichero Markdown.

## Seguridad

| Capa | Medida |
|---|---|
| Credenciales | Sin claves estáticas: perfil de AWS (CLI o SSO) que asume `app-runtime`; `~/.aws` montado en solo lectura; OIDC en GitHub Actions |
| Red | El backend no publica puertos; solo nginx expone `:8080`; mismo origen y sin CORS |
| Navegador | CSP `'self'` sin `unsafe-inline`; todo el contenido dinámico se pinta con nodos DOM; fuentes e imágenes autoalojadas |
| Contenedores | Usuario no root, `read_only`, `tmpfs` en `/tmp` y `no-new-privileges` |
| Costes | Mensajes de 500 caracteres como máximo, 10 preguntas por minuto e IP, y alarma de AWS Budgets |
| Información interna | Solo `/api/health` (`{"status": "ok"}`); documentación de la API desactivada salvo en desarrollo |
