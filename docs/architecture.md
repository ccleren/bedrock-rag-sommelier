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
    kb["Knowledge Base<br/>Retrieve"]
    emb["Titan Text<br/>Embeddings V2"]
    vec[("S3 Vectors<br/>bucket + índice")]
    llm["Nova 2 Lite · Converse<br/>inference profile EU"]
    docs[("S3<br/>bucket de documentos")]
  end

  api --> sts
  api -->|"2 búsquedas"| kb
  kb --> emb
  kb --> vec
  api -->|"prompt + documentos"| llm
  docs -.->|"ingesta"| kb
```

## Flujo de una pregunta

```mermaid
sequenceDiagram
  autonumber
  participant U as Navegador
  participant N as nginx
  participant A as FastAPI
  participant B as Knowledge Base (Retrieve)
  participant V as S3 Vectors
  participant M as Nova 2 Lite (Converse, perfil EU)

  U->>N: POST /api/chat {message, wine_id}
  N->>A: proxy + X-Real-IP
  A->>A: validación (Pydantic) y rate limit por IP
  A->>B: retrieve (filtro doc_type = wine, 5 resultados)
  A->>B: retrieve (sin filtro, 5 resultados)
  B->>V: embedding de la pregunta (Titan V2) y búsqueda vectorial
  V-->>B: documentos + metadatos (doc_id)
  B-->>A: resultados de las dos búsquedas
  A->>A: une sin duplicados, añade el vino de la ficha y los precios del catálogo
  A->>M: converse (prompt del sumiller + documentos + pregunta)
  M-->>A: respuesta + línea FUENTES
  A->>A: FUENTES y vinos nombrados → fuentes y tarjetas
  A-->>N: {answer, sources, wines}
  N-->>U: JSON
  U->>U: render con nodos DOM (sin innerHTML)
```

1. **Frontend**: el panel del sumiller envía la pregunta a `/api/chat`, en el mismo origen. Si la pregunta se hace desde una ficha, añade el `wine_id`.
2. **nginx**: hace de proxy al backend por la red interna de Docker. Fija `X-Real-IP` con la IP real del cliente y limita el cuerpo a 16 KB.
3. **FastAPI** valida el mensaje (no vacío y como mucho 500 caracteres) y aplica un *rate limit* de 10 peticiones por minuto e IP.
4. **Dos búsquedas** con `Retrieve` en la Knowledge Base (Titan Text Embeddings V2 + S3 Vectors): una filtrada a las fichas de vino (`doc_type = wine`) y otra en todo el contenido, con 5 resultados cada una. Con una sola búsqueda, las guías de maridaje ocupaban todos los huecos y no llegaba ningún vino ([ADR-11](decisions.md#adr-11--dos-búsquedas-retrieve-y-generación-con-converse)).
5. **Prompt**: el backend une los resultados sin duplicados, añade el vino de la ficha si llega `wine_id` e inserta el precio de cada vino desde el catálogo. Cada documento va marcado con su id y su tipo (vino, guía o tienda).
6. **Converse**: Nova 2 Lite genera la respuesta con el prompt del sumiller (`assistant.py`) y termina con una línea `FUENTES: …`.
7. **Fuentes**: el backend retira esa línea del texto y construye, sin duplicados:
   - `sources`: los documentos citados que de verdad recibió el modelo, más los vinos que nombra;
   - `wines`: esos vinos, como tarjetas con los datos del catálogo.
8. **Errores**: un fallo de Bedrock se registra en el log con una pista útil y se devuelve un 502 genérico. Nunca hay respuestas simuladas.

Los permisos los da el rol `app-runtime`, que el backend asume con el perfil `envero-app`:
- `Retrieve`, solo sobre la Knowledge Base;
- `InvokeModel` y `GetInferenceProfile` sobre el *inference profile* y, solo a través de ese perfil, `InvokeModel` sobre Nova 2 Lite en las regiones europeas a las que enruta.

## Flujo de ingesta

```mermaid
flowchart LR
  md["knowledge-base/**/*.md"] --> val["validate-kb.py --build-dir<br/>valida, quita el YAML y añade un resumen"]
  val --> sync["aws s3 sync --delete<br/>wines/ guides/ store/"]
  sync --> s3[("Bucket de documentos")]
  s3 --> job["StartIngestionJob"]
  job --> chunk["Sin chunking<br/>1 documento = 1 vector"]
  chunk --> emb["Titan V2<br/>1024 dims"]
  emb --> vec[("Índice S3 Vectors")]
```

- Lo ejecuta `scripts/sync-kb.sh`, en local o desde el workflow `kb-sync.yml` cuando cambia `knowledge-base/` en `main`.
- Lo que se sube no es el Markdown tal cual: `validate-kb.py --build-dir` quita el *front matter* YAML y pone delante un resumen en lenguaje natural (en un vino: tipo, D.O., uvas, precio, estilo y maridaje), que mejora mucho la búsqueda ([ADR-05](decisions.md#adr-05--un-documento-por-fragmento-indexado-con-un-resumen)).
- El script espera a que el *ingestion job* termine en `COMPLETE` o `FAILED` y muestra las estadísticas.
- Terraform no lanza la ingesta: solo crea los recursos.
- El índice declara `AMAZON_BEDROCK_TEXT` y `AMAZON_BEDROCK_METADATA` como metadatos **no filtrables**. Sin ellos, la ingesta falla, porque el texto de cada documento supera el límite de 2 KB de los metadatos filtrables. `doc_type` sí es filtrable: es lo que usa la búsqueda de solo vinos.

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
