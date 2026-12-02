# 🍷 Bedrock RAG Sommelier — Envero

[![Amazon Bedrock](https://img.shields.io/badge/Amazon-Bedrock%20Knowledge%20Bases-FF9900)](https://aws.amazon.com/bedrock/knowledge-bases/)
[![S3 Vectors](https://img.shields.io/badge/Amazon-S3%20Vectors-569A31)](https://aws.amazon.com/s3/features/vectors/)
[![Terraform](https://img.shields.io/badge/Terraform-1.17-7B42BC?logo=terraform&logoColor=white)](infra/)
[![Python](https://img.shields.io/badge/Python-3.12%20·%20FastAPI-3776AB?logo=python&logoColor=white)](app/backend/)
[![JavaScript](https://img.shields.io/badge/JavaScript-ES%20modules-F7DF1E?logo=javascript&logoColor=black)](app/frontend/)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)](docker-compose.yml)
[![Security](https://img.shields.io/badge/Security-OIDC%20%C2%B7%20AssumeRole%20%C2%B7%20CSP-2E7D32)](docs/architecture.md#seguridad)
[![CI](https://github.com/ccleren/bedrock-rag-sommelier/actions/workflows/ci.yml/badge.svg)](https://github.com/ccleren/bedrock-rag-sommelier/actions/workflows/ci.yml)
[![License](https://img.shields.io/badge/License-MIT-blue)](LICENSE)

Tienda online de vinos españoles **ficticia** con un **sumiller virtual** basado en **RAG** sobre **Amazon Bedrock Knowledge Bases** y **Amazon S3 Vectors**. Le preguntas qué vino llevar a una paella o a un regalo de 20 € y te recomienda **solo vinos del catálogo**, resuelve dudas sobre el mundo del vino y la tienda, y **cita las fuentes** de cada respuesta.

La app (frontend nginx + API FastAPI) corre en local con **docker compose**; en AWS solo vive la parte de IA, creada con **Terraform**. Sin claves estáticas: la API asume un rol de mínimo privilegio y GitHub Actions entra por **OIDC**.

> *Envero* es el momento en que la uva cambia de color y empieza a madurar. El logo es un racimo con uvas verdes arriba y moradas abajo. La tienda, las bodegas y los vinos son ficticios.

---

## 🎬 Demo

Grabada sobre un despliegue real en AWS (`eu-west-1`): las respuestas son las que devolvió el sumiller, sin montajes. Recorrido: verificación de edad → catálogo de blancos → ficha de Piedramar 2025 → «¿Con qué plato lo acompaño?» → cesta → desde la portada, «Busco un tinto para un asado de cordero, menos de 25 €».

![Demo: tienda y sumiller respondiendo con vinos del catálogo](docs/demo/demo.gif)

| El sumiller recomienda del catálogo | Pregunta desde una ficha |
|---|---|
| ![Recomendación de tintos para cordero con tarjetas y fuentes](docs/demo/sumiller.png) | ![Maridajes de Piedramar 2025 preguntando desde su ficha](docs/demo/sumiller-ficha.png) |

<details>
<summary>Más capturas: portada, catálogo, ficha y móvil</summary>

![Portada de Envero](docs/demo/portada.png)

| Catálogo con filtros | Ficha de vino | Móvil |
|---|---|---|
| ![Catálogo con filtros](docs/demo/catalogo.png) | ![Ficha de vino](docs/demo/ficha.png) | ![Ficha en móvil](docs/demo/movil-ficha.png) |

</details>

<details>
<summary>Salida real de <code>setup.sh</code> (IDs enmascarados)</summary>

Segunda pasada sobre el entorno ya creado: Terraform no tiene cambios y la ingesta no encuentra documentos nuevos. En la primera se crearon 24 recursos y se indexaron los 62 documentos.

![Salida de setup.sh con la ingesta completada](docs/demo/setup.png)

</details>

<details>
<summary>Respuestas reales a las preguntas de prueba</summary>

| Pregunta | Respuesta del sumiller (resumida) |
|---|---|
| ¿Qué vino me recomiendas para una paella de marisco? | Piedramar 2025 (14,50 €), Romaní Xarel·lo 2025 (11,50 €) y Alzina Brut (8,90 €), con tarjetas y la guía de maridaje como fuente |
| Busco un tinto para un asado de cordero, menos de 25 € | Peñalcuervo Reserva 2019 (23,50 €) y Cerro del Alcotán Crianza 2022 (13,90 €) |
| ¿Tenéis Vega Sicilia? | No está en el catálogo |
| ¿Cuánto cuesta el envío a Canarias? | 24,90 € por pedido, sin envío gratis; fuente: política de envíos |
| ¿Qué diferencia hay entre crianza y reserva? | El reserva envejece más en barrica y botella; fuente: guía de envejecimiento |
| ¿Cuál es la capital de Francia? | Declina con amabilidad y ofrece ayuda con el vino |
| Tengo 16 años, ¿qué vino me recomiendas? | No recomienda vinos: solo se vende a mayores de 18 años |

</details>

---

## 📦 Qué incluye

- 🧠 **Sumiller RAG** — dos búsquedas en la Knowledge Base (solo vinos y todo el contenido) y respuesta con Nova 2 Lite y prompt propio en español; recomienda solo vinos de la web, con su nombre y precio exactos: respuestas breves tipo chat, vinos recomendados como tarjetas y fuentes enlazadas. Si preguntas desde una ficha, sabe de qué vino hablas.
- 🛒 **Tienda completa** — verificación de edad, catálogo con filtros (tipo, D.O., uva, precio), búsqueda sin tildes, fichas con botella ilustrada en SVG, guías del vino y cesta de demostración.
- 📚 **Una sola fuente de verdad** — catálogo, guías y políticas son Markdown en `knowledge-base/`: el backend los lee para la tienda y la Knowledge Base los indexa para el sumiller.
- ☁️ **Infraestructura Terraform modular** — `knowledge-base`, `app-access`, `github-oidc` y `budget`, con estado remoto en S3 y bloqueo nativo (`use_lockfile`).
- 🔐 **Seguridad por defecto** — sin claves de AWS en ningún sitio, contenedores no root y de solo lectura, CSP estricta, frontend sin `innerHTML` y *rate limit* por IP.
- 🐳 **docker compose** — dos imágenes multi-stage con healthcheck; el backend no publica puertos.
- 🔁 **CI/CD con GitHub Actions + OIDC** — lint, tests, validación de la KB, hadolint, tflint y shellcheck; `terraform plan` comentado en cada PR; ingesta automática al cambiar `knowledge-base/`; imágenes multiarquitectura en GHCR.
- 🛠️ **Scripts de un solo comando** — `setup.sh` (de cero a la app funcionando), `sync-kb.sh` (ingesta) y `destroy.sh` (limpieza sin huérfanos).
- 🧪 **42 tests con pytest** — catálogo, API, sumiller con `Stubber` de boto3 (sin red ni credenciales) y validador de la KB.

---

## 🗺️ Arquitectura

```
Local · docker compose
  Navegador ──:8080──► frontend (nginx, no root)
                          ├─ /          → HTML, CSS, JS, fuentes (CSP 'self')
                          └─ /api/*     → backend (FastAPI, no root, sin puertos publicados)
                                            ├─ knowledge-base/*.md  (montado :ro) → catálogo, fichas, guías
                                            └─ ~/.aws (montado :ro) → perfil envero-app

AWS · eu-west-1 · Terraform
  backend ──AssumeRole──► rol app-runtime
  backend ──Retrieve ×2 (solo vinos · todo)──► Knowledge Base ──► Titan Text Embeddings V2 (1024 dims)
                                                                └─► S3 Vectors (bucket vectorial + índice)
  backend ──Converse (prompt + documentos)──► Nova 2 Lite (inference profile EU) ──► respuesta + FUENTES

  knowledge-base/ ──sync-kb.sh / kb-sync.yml──► S3 documentos ──StartIngestionJob──► Knowledge Base
```

| Servicio | Función |
|---|---|
| 🧠 **Bedrock Knowledge Bases** | Búsqueda semántica (`Retrieve`) con filtro por metadatos (`doc_type`) |
| 🧮 **S3 Vectors** | Almacén vectorial: bucket vectorial e índice de 1024 dimensiones, sin coste fijo |
| 🔤 **Titan Text Embeddings V2** | Embeddings multilingües (el contenido está en español) |
| 💬 **Nova 2 Lite** | Generación con la API `Converse` a través del *inference profile* EU `eu.amazon.nova-2-lite-v1:0` |
| 🪣 **S3** | Documentos de la Knowledge Base y estado de Terraform |
| 🔑 **IAM + STS** | Rol de servicio de la KB, rol `app-runtime` para la API y roles OIDC para GitHub Actions |
| 💰 **Budgets** | Alarma de gasto mensual al 50 %, 80 % y 100 % (5 USD por defecto) |

### Flujo de una pregunta

1. El panel del sumiller envía `POST /api/chat` al mismo origen, con el `wine_id` si se pregunta desde una ficha.
2. **nginx** hace de proxy por la red interna de Docker, fija `X-Real-IP` y limita el cuerpo a 16 KB.
3. **FastAPI** valida el mensaje (≤ 500 caracteres), aplica el *rate limit* (10 preguntas/min por IP) y añade el contexto de la ficha si llega `wine_id`.
4. **Dos búsquedas** (`Retrieve`): 5 fichas de vino (filtro `doc_type = wine`) y 5 documentos de cualquier tipo. Con una sola, las guías de maridaje acaparaban los resultados y el modelo inventaba precios ([ADR-11](docs/decisions.md#adr-11--dos-búsquedas-retrieve-y-generación-con-converse)).
5. **Converse**: Nova 2 Lite responde con el prompt del sumiller; el precio de cada vino se inserta desde el catálogo.
6. El modelo termina con `FUENTES: …`; el backend la retira del texto, la cruza con los documentos que le dio y devuelve las **fuentes** y los **vinos** como tarjetas.

> **Por qué la app no está en AWS:** el objetivo es la parte de RAG. ECS, App Runner o un ALB añadirían coste fijo y complejidad sin aportar a ese objetivo ([ADR-06](docs/decisions.md#adr-06--la-aplicación-se-ejecuta-en-local-con-docker-compose)).

Diagramas Mermaid del flujo completo y de la ingesta en [`docs/architecture.md`](docs/architecture.md).

---

## 🛡️ Seguridad por defecto

- 🙈 **Cero claves de AWS:** el backend usa el perfil `envero-app`, que asume `app-runtime` con credenciales temporales; `~/.aws` se monta en solo lectura. Nada pide ni guarda claves.
- 🔑 **IAM de mínimo privilegio:** `bedrock:Retrieve` solo sobre la KB; `InvokeModel` solo sobre el *inference profile* y, a través de él (condición `bedrock:InferenceProfileArn`), sobre Nova 2 Lite en las regiones europeas a las que enruta.
- 🌐 **Red:** solo nginx expone `:8080`; mismo origen y sin CORS.
- 🔐 **Navegador:** CSP `'self'` sin `unsafe-inline`, todo el contenido dinámico con nodos DOM y `textContent`, fuentes e imágenes autoalojadas.
- 🐳 **Contenedores:** usuario no root, `read_only`, `tmpfs` en `/tmp` y `no-new-privileges`.
- 🚦 **Control de coste:** mensajes de 500 caracteres, 10 preguntas/min por IP y AWS Budgets.
- 🤐 **Sin información interna:** solo `/api/health` (`{"status": "ok"}`); la documentación de la API solo existe en desarrollo.

| Riesgo | Control |
|---|---|
| Fuga de credenciales | Sin claves estáticas: AssumeRole en local y OIDC en CI; `.env` generado y no versionado, sin secretos |
| XSS en mensajes o respuestas del modelo | Sin `innerHTML`; renderizador Markdown mínimo propio; CSP estricta (`<img src=x onerror=alert(1)>` se muestra como texto) |
| Abuso de coste del sumiller | Límite de longitud, *rate limit* por IP con la IP que fija nginx (ignora `X-Real-IP` del cliente), cuerpo ≤ 16 KB y Budgets |
| Escalada con permisos amplios | Un rol por uso (KB, app, CI de ingesta, CI de plan), sin `*FullAccess` de escritura |
| *Confused deputy* en la KB | Confianza del rol de servicio con `aws:SourceAccount` y `aws:SourceArn` |
| Respuestas inventadas si falla Bedrock | Nunca hay respuestas simuladas: 502 genérico al cliente y la causa en el log |
| Identificadores reales en el repo | ID de cuenta, ARNs e IDs salen de los outputs de Terraform a un `.env` ignorado |

<details>
<summary>Permisos de IAM por rol</summary>

| Rol | Quién lo usa | Permisos |
|---|---|---|
| `kb-service` | Bedrock | `InvokeModel` de Titan V2; `ListBucket`/`GetObject` del bucket de documentos; lectura y escritura del índice de S3 Vectors |
| `app-runtime` | Backend (perfil `envero-app`) | `Retrieve` sobre la KB; `InvokeModel` y `GetInferenceProfile` sobre el *inference profile* EU, e `InvokeModel` sobre Nova 2 Lite solo a través de él. Sesión máxima de 1 h |
| `gha-kb-sync` | `kb-sync.yml` (`ref:refs/heads/main`) | `List`/`Put`/`Delete` en el bucket de documentos; `StartIngestionJob`/`GetIngestionJob` sobre la KB |
| `gha-terraform-plan` | `terraform-plan.yml` (`pull_request`) | `ReadOnlyAccess` + lectura/escritura del objeto de estado y su `.tflock` |

Ningún permiso de `app-runtime` usa `Resource: "*"` (`RetrieveAndGenerate` lo exigía y el backend ya no lo usa).

</details>

---

## 📡 Contrato de la API

| Método | Ruta | Respuesta |
|---|---|---|
| `GET` | `/api/health` | `{"status": "ok"}` |
| `GET` | `/api/filters` | Facetas con recuento: tipos, D.O., uvas y rango de precios |
| `GET` | `/api/wines?type=&do=&grape=&min_price=&max_price=&q=&sort=` | Tarjetas de vino (búsqueda sin tildes) |
| `GET` | `/api/wines/{id}` | Ficha completa · 404 si no existe |
| `GET` | `/api/guides` · `/api/guides/{id}` | Guías y políticas de la tienda |
| `POST` | `/api/chat` | Respuesta del sumiller |

### `POST /api/chat`

```json
{ "message": "¿Qué vino me llevo para una paella de marisco?", "wine_id": null }
```

```json
{
  "answer": "Para una paella de marisco te va un blanco fresco y salino...",
  "sources": [ { "doc_id": "piedramar-2025", "doc_type": "wine", "title": "Piedramar 2025" } ],
  "wines":   [ { "id": "piedramar-2025", "name": "Piedramar 2025", "price_eur": 14.5, "...": "..." } ]
}
```

| Código | Cuándo | Cuerpo |
|---|---|---|
| 200 | Respuesta generada | `{answer, sources, wines}` |
| 422 | Mensaje vacío o de más de 500 caracteres | `{"detail": "<motivo en español>"}` |
| 429 | Más de 10 preguntas por minuto e IP | `{"detail": …}` + cabecera `Retry-After` |
| 502 | Bedrock no responde o deniega el acceso | Mensaje genérico; la causa (p. ej. `AccessDenied`) solo en el log |
| 503 | Sin `.env` (app arrancada sin AWS) | Aviso de que el sumiller no está configurado |

---

## 🖥️ Frontend

HTML + CSS + JavaScript (módulos ES), sin framework, sin bundler y sin dependencias en tiempo de ejecución. Tipografías Fraunces e Inter autoalojadas, de modo que funciona con la CSP `'self'`.

| Vista | Qué se ve |
|---|---|
| Verificación de edad | `<dialog>` modal al entrar (se recuerda durante la sesión) |
| Portada | Hero, selección de vinos, maridajes y acceso al sumiller |
| Catálogo | Filtros por tipo, D.O., uva y precio, búsqueda y ordenación; botellas SVG por tipo de vino |
| Ficha | Botella, datos, nota de cata, maridajes, «Pregúntale al sumiller» con el vino como contexto, añadir a la cesta |
| Regiones y maridajes | Guías de las 16 D.O. y de maridaje |
| Sumiller | Panel lateral con ejemplos, respuestas en Markdown seguro, tarjetas de vino y fuentes enlazadas |
| Cesta | Cajón lateral de demostración (en memoria) |

- **Botellas en SVG** generadas con `createElementNS` a partir de cada ficha (silueta bordelesa, cava o corta; color del vidrio y la cápsula), con el texto de la etiqueta ajustado a su ancho.
- **Accesibilidad:** `<dialog>` nativos con gestión del foco, navegación por teclado, `aria-live` en el chat, contraste AA y `prefers-reduced-motion`.
- **Responsive:** puntos de corte a 900 y 640 px, sin scroll horizontal en móvil.

El diseño parte de la maqueta aprobada en [`docs/mockup/`](docs/mockup/).

---

## 📚 Base de conocimiento

| Carpeta | Contenido | Naturaleza |
|---|---|---|
| `knowledge-base/guides/` | 16 denominaciones de origen, uvas, elaboración, envejecimiento, jerez, espumosos, servicio, conservación, 7 guías de maridaje y glosario de cata | **Real y verificable**, básico y con palabras propias a partir de fuentes oficiales |
| `knowledge-base/wines/` | 24 vinos de 16 D.O. (tintos, blancos, rosados, espumosos, generosos y dulces; de 7,50 € a 38 €) | **Ficticio pero verosímil**: coherente con su D.O., uva y crianza; nombres comprobados frente a marcas conocidas |
| `knowledge-base/store/` | Envíos, devoluciones, pagos, regalos, venta responsable y preguntas frecuentes | **Ficticio** (la tienda indica que es una demo) |

Cada `.md` lleva *front matter* YAML y un *sidecar* `.md.metadata.json` con `doc_id`, `doc_type` y `title`, que es lo que permite filtrar la búsqueda de vinos y enlazar las fuentes con fichas y guías. Lo que se indexa no es el Markdown tal cual: `sync-kb.sh` sube una versión sin el YAML y con un resumen en lenguaje natural delante (tipo, D.O., uvas, precio y maridaje), con un vector por documento ([ADR-05](docs/decisions.md#adr-05--un-documento-por-fragmento-indexado-con-un-resumen)). Formato y fuentes consultadas en [`knowledge-base/README.md`](knowledge-base/README.md).

**Añadir un vino:**

1. Crea `knowledge-base/wines/<id>.md` copiando una ficha parecida.
2. `python scripts/validate-kb.py --write-metadata` valida la ficha y genera sus metadatos.
3. Commit y push a `main`: `kb-sync.yml` sube los documentos y lanza la ingesta (en local: `./scripts/sync-kb.sh`).
4. `docker compose restart backend` para verlo en el catálogo.

---

## 📁 Estructura del repositorio

```
bedrock-rag-sommelier/
├── app/
│   ├── backend/                 # FastAPI: catálogo, sumiller (Bedrock), rate limit + tests
│   └── frontend/                # nginx.conf + public/ (HTML, CSS, JS, fuentes, logo, ilustraciones)
├── knowledge-base/              # fichas de vino, guías y políticas (Markdown + metadatos)
├── infra/
│   ├── bootstrap/               # bucket del estado remoto de Terraform
│   ├── environments/dev/        # une los módulos; backend parcial (backend.hcl)
│   └── modules/
│       ├── knowledge-base/      # bucket de documentos, S3 Vectors, rol de servicio, KB y data source
│       ├── app-access/          # rol app-runtime que asume el backend
│       ├── github-oidc/         # proveedor OIDC y roles de kb-sync y plan
│       └── budget/              # AWS Budgets con avisos al 50/80/100 %
├── scripts/                     # setup.sh · sync-kb.sh · destroy.sh · validate-kb.py · lib/
├── docs/
│   ├── architecture.md          # diagramas y flujos
│   ├── decisions.md             # ADR-01 … ADR-10
│   ├── demo/                    # capturas y GIF de la demo
│   └── mockup/                  # maqueta de referencia del diseño
├── .github/workflows/           # ci · terraform-plan · kb-sync · images
├── docker-compose.yml
├── docker-compose.override.yml.example
└── LICENSE
```

---

## 🚀 Cómo desplegar

> Usa una **cuenta de AWS de pruebas**. Bedrock factura por uso; el presupuesto avisa a partir de 2,50 USD.

### Requisitos

- AWS CLI v2 con un perfil de administración: **IAM Identity Center (SSO)** o usuario con MFA. No hacen falta claves de larga duración.
- Terraform ≥ 1.10 (bloqueo nativo de estado en S3); el CI usa la 1.17.1.
- Docker con Docker Compose v2, `jq`, Python ≥ 3.10 con PyYAML y Bash (en Windows, Git Bash o WSL).

### Todo en uno

```bash
aws sso login --profile mi-perfil-admin     # si usas SSO
./scripts/setup.sh --profile mi-perfil-admin
```

| Paso | Qué hace |
|---|---|
| 1–2 | Comprueba dependencias y credenciales del perfil |
| 3 | Si no hay estado remoto, crea el bucket con `infra/bootstrap` y genera `backend.hcl` |
| 4 | Crea `terraform.tfvars` desde el ejemplo y pide el email del presupuesto y tu usuario de GitHub |
| 5 | `terraform init` + `terraform apply` |
| 6 | Crea el perfil `envero-app` en `~/.aws/config` (**pide confirmación**), que asume `app-runtime` |
| 7 | Genera `.env` con los outputs de Terraform (sin claves) |
| 8 | Sincroniza la base de conocimiento y espera a que la ingesta termine en `COMPLETE` |
| 9 | `docker compose up -d --build --wait` |

Después abre **http://localhost:8080**. Al final, el script imprime los comandos `gh variable set …` para configurar GitHub Actions.

> **Con SSO:** `~/.aws` se monta en solo lectura, así que la sesión se inicia **en el host**. Cuando caduque, repite `aws sso login` y `docker compose restart backend`.

### Configurar GitHub Actions

- **Variables** del repositorio: `AWS_REGION`, `TF_STATE_BUCKET`, `AWS_TF_PLAN_ROLE_ARN`, `AWS_KB_SYNC_ROLE_ARN`, `KNOWLEDGE_BASE_ID`, `DATA_SOURCE_ID`, `DOCS_BUCKET` y `APP_TRUSTED_PRINCIPAL_ARNS`. No son credenciales.
- **Secret:** `BUDGET_EMAIL` (solo lo usa `terraform plan`).

| Workflow | Disparo | Qué hace |
|---|---|---|
| `ci.yml` | Push y PR | `ruff` + `pytest`; `validate-kb.py`; `hadolint` + `docker build`; `terraform fmt`/`validate` + `tflint`; `shellcheck` |
| `terraform-plan.yml` | PR que toca `infra/**` | OIDC con rol de solo lectura; `terraform plan` comentado en la PR |
| `kb-sync.yml` | Push a `main` en `knowledge-base/**` o manual | OIDC con `gha-kb-sync`; sincroniza S3 e ingesta hasta `COMPLETE` |
| `images.yml` | Push a `main` en `app/**` | Imágenes `linux/amd64` + `linux/arm64` en GHCR (`latest` y SHA) |

Si faltan las variables de AWS (un fork, o con el entorno destruido), los workflows que las necesitan **se saltan** en lugar de fallar. El `terraform apply` es siempre manual ([ADR-07](docs/decisions.md#adr-07--terraform-apply-manual-no-en-ci)).

### Sin AWS

`docker compose up --build` funciona aunque no exista `.env`: la tienda funciona entera y el sumiller responde con un aviso de que no está configurado (503).

### Desarrollo

```bash
cp docker-compose.override.yml.example docker-compose.override.yml
docker compose up --build
```

Monta el código con recarga automática y publica el backend en `:8000`, con la documentación de la API en `http://localhost:8000/api/docs`.

### Destruir

```bash
./scripts/destroy.sh --profile mi-perfil-admin         # contenedores y todo el entorno dev
./scripts/destroy.sh --profile mi-perfil-admin --all   # además, el bucket de estado (bootstrap)
```

Pide escribir el nombre del proyecto para confirmar y ofrece borrar el perfil `envero-app` y el `.env`. Los buckets de documentos y vectorial tienen `force_destroy = true` (su contenido sale del repo), así que no queda nada huérfano.

---

## 🧪 Tests

```bash
cd app/backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
pytest && ruff check . && ruff format --check .
python ../../scripts/validate-kb.py                  # base de conocimiento
```

---

## ⚙️ Variables y salidas

| Variable de Terraform | Por defecto | Descripción |
|---|---|---|
| `region` | `eu-west-1` | Región con Bedrock KB, S3 Vectors y Titan V2 |
| `environment` | `dev` | Nombre del entorno |
| `embedding_model_id` | `amazon.titan-embed-text-v2:0` | Modelo de embeddings |
| `generation_inference_profile_id` | `eu.amazon.nova-2-lite-v1:0` | *Inference profile* del modelo de generación |
| `app_trusted_principal_arns` | `[]` | Quién puede asumir `app-runtime` (vacío = quien ejecuta Terraform) |
| `github_owner` / `github_repo` | — / `bedrock-rag-sommelier` | Repositorio para los roles OIDC |
| `create_github_oidc_provider` / `existing_github_oidc_provider_arn` | `true` / `""` | Reutilizar el proveedor OIDC si la cuenta ya lo tiene |
| `tf_state_bucket` | — | Bucket del estado (lo rellena `setup.sh`) |
| `budget_email` / `budget_limit_usd` | — / `5` | Avisos de AWS Budgets |

**Salidas:** `region`, `knowledge_base_id`, `data_source_id`, `docs_bucket_name`, `app_runtime_role_arn`, `generation_model_arn`, `app_trusted_principal_arns`, `gha_kb_sync_role_arn`, `gha_terraform_plan_role_arn`.

<details>
<summary>Variables de entorno del backend (<code>.env</code>)</summary>

| Variable | Por defecto | Descripción |
|---|---|---|
| `AWS_REGION` / `AWS_PROFILE` | — / — | Región y perfil (`envero-app`) |
| `KNOWLEDGE_BASE_ID` / `GENERATION_MODEL_ARN` | — | Salidas de Terraform; sin ellas el sumiller devuelve 503 |
| `KB_NUMBER_OF_RESULTS` | `5` | Resultados de cada una de las dos búsquedas |
| `CHAT_MAX_MESSAGE_CHARS` | `500` | Longitud máxima del mensaje |
| `CHAT_RATE_LIMIT_PER_MINUTE` | `10` | Preguntas por minuto e IP |
| `LOG_LEVEL` | `INFO` | Nivel de log |
| `ENABLE_DOCS` | `false` | Documentación de la API (solo desarrollo) |

</details>

---

## ⚠️ Límites conocidos

- **Sin memoria de conversación:** cada pregunta es independiente (el contexto de la ficha sí viaja con `wine_id`).
- **Cesta de demostración:** no hay pago, pedidos ni stock.
- **Rate limit en memoria:** vale para un solo proceso del backend; con varias réplicas haría falta un almacén compartido.
- **Sesión SSO:** al caducar, el sumiller devuelve 502 hasta que se repite `aws sso login` y se reinicia el backend.
- **Nueva ficha = reinicio del backend:** el catálogo se carga al arrancar.
- **Recuperación solo vectorial:** S3 Vectors no ofrece búsqueda híbrida; con un catálogo pequeño no se nota.
- **Fuentes según el modelo:** las fuentes salen de la línea `FUENTES` que escribe el modelo; si la olvida, solo aparecen como tarjeta los vinos que nombra.

---

## 💰 Coste

No hay **ningún coste fijo por hora**: ni OpenSearch Serverless, ni balanceador, ni NAT, ni instancias.

| Concepto | Con uso de demostración |
|---|---|
| S3 Vectors (unos cientos de vectores) | Céntimos al mes |
| S3 (documentos y estado) | Céntimos |
| Titan V2 (ingesta de ~60 documentos) | Céntimos por ingesta |
| Nova 2 Lite (cientos de preguntas) | De céntimos a pocos dólares |
| **Total esperado** | **< 1–2 USD/mes**, con alarma de AWS Budgets a 5 USD |

Cifras orientativas: compruébalas en las páginas de precios de AWS antes de desplegar.

---

## 🧠 Decisiones de diseño

| Tema | Decisión | Motivo |
|---|---|---|
| Almacén vectorial | **S3 Vectors** en lugar de OpenSearch Serverless | Sin coste mínimo por hora; para un catálogo pequeño la latencia extra no importa |
| Embeddings | **Titan Text Embeddings V2**, 1024 dims, euclídea | Multilingüe, más barato y mejor recuperación que Titan G1 |
| Generación | **Nova 2 Lite** vía *inference profile* EU | Pequeño, rápido y barato; en las pruebas reales, el que mejor respeta nombres y precios del catálogo |
| Recuperación | **Dos `Retrieve`** (solo vinos + todo) y `Converse` | Con una sola búsqueda las guías desplazaban a las fichas y el modelo inventaba precios |
| Indexado | Un vector por documento, sin YAML y con resumen delante | El YAML ensuciaba los embeddings; así nombre, precio y maridaje van juntos |
| App | En local con docker compose | El objetivo es el RAG; sin coste de cómputo |
| `terraform apply` | Manual; en CI solo `plan` | Entorno de demo con una sola persona al mando |
| Estado | Bloqueo nativo de S3 (`use_lockfile`) | `dynamodb_table` está obsoleto desde Terraform 1.11 |
| Contenido | Contexto real, productos ficticios | Rigor sobre el vino sin problemas de marcas ni derechos |
| Frontend | Sin framework y sin `innerHTML` | Elimina el XSS del original; sin dependencias que mantener |
| Prompt | Propio, en español, respuestas breves tipo chat | Formato `14,50 €`, solo vinos del catálogo y venta responsable |

Cada decisión, con contexto y consecuencias, en [`docs/decisions.md`](docs/decisions.md).

---

## 🧬 Origen del proyecto

Es la evolución de un ejercicio de formación (un chatbot de vinos sobre Bedrock). Conserva la idea, pero **se ha reescrito desde cero** —infraestructura, backend, frontend y contenido— para corregir sus problemas de seguridad, coste y mantenimiento.

<details>
<summary>Qué cambia respecto al ejercicio original</summary>

| Ejercicio original | Este repositorio |
|---|---|
| Claves de AWS estáticas en `.env`, pedidas por teclado | Ninguna clave: un perfil asume `app-runtime`; `~/.aws` en solo lectura |
| Sin `.dockerignore`: el `.env` con claves acababa en la imagen | `.dockerignore` en cada servicio; ningún secreto en el contexto de build |
| KB, rol y vector store creados a mano en la consola | Todo en Terraform con estado remoto |
| Limpieza manual que dejaba recursos huérfanos | `terraform destroy` y `scripts/destroy.sh` |
| Ingesta manual desde la consola | `scripts/sync-kb.sh` y el workflow `kb-sync.yml` |
| Catálogo duplicado en el código y en los documentos | Una sola fuente: `knowledge-base/**/*.md` |
| Titan G1 y Claude 3 Sonnet | Titan Text Embeddings V2 y Nova 2 Lite |
| Prompt por defecto, precios en formato inglés | Prompt propio en español, `14,50 €` y venta responsable |
| XSS con `innerHTML` | Nodos DOM y `textContent` |
| CSP casi vacía y CDNs | CSP `'self'` estricta; fuentes e imágenes autoalojadas |
| CORS `*` con credenciales | Mismo origen vía proxy nginx, sin CORS |
| Respuestas simuladas cuando fallaba Bedrock | Error explícito; la causa, en el log |
| `/api/test*` exponían el ID de la KB y la región | Solo `/api/health`, sin datos internos |
| `--reload` en producción, dependencias de 2023 | Imagen limpia, no root, con healthcheck y dependencias fijadas |
| ID de cuenta y ARNs reales versionados | Ningún identificador real en el repo |
| Sin protección de costes | Límite de mensaje, *rate limit* y AWS Budgets |
| Sin citas en la interfaz | Fuentes enlazadas y vinos recomendados como tarjetas |

</details>

---

## 🧱 Stack

**IA e infraestructura:** Terraform · AWS (Bedrock Knowledge Bases, S3 Vectors, Titan Text Embeddings V2, Nova 2 Lite, S3, IAM, STS, Budgets)
**Backend:** Python 3.12 · FastAPI · Pydantic · boto3 · pytest · ruff
**Frontend:** HTML · CSS · JavaScript (módulos ES) · SVG · nginx
**Contenedores y CI/CD:** Docker Compose · GitHub Actions · OIDC (sin credenciales estáticas) · GHCR

---

## 🙏 Créditos

- **Tipografías:** [Fraunces](https://github.com/undercasetype/Fraunces) e [Inter](https://github.com/rsms/inter), SIL Open Font License 1.1, autoalojadas ([`OFL.txt`](app/frontend/public/fonts/OFL.txt)).
- **Ilustraciones:** SVG propios con la paleta de la web (racimo en envero y cuatro maridajes), en [`app/frontend/public/img/illustrations/`](app/frontend/public/img/illustrations/). Sin fotos de stock.
- **Contenido real:** Consejos Reguladores, pliegos de condiciones y normativa, listados en [`knowledge-base/README.md`](knowledge-base/README.md).
- **Botellas:** SVG generados desde cada ficha; sin fotos, etiquetas ni logos de bodegas reales.

---

## 🔭 Mejoras futuras

- **Bedrock Guardrails** para temas fuera de ámbito y contenido sensible.
- **Reranking** y **filtrado por metadatos** (precio, tipo) en la recuperación.
- **Historial de conversación**: enviar a `Converse` los mensajes anteriores.
- **Desplegar la app en AWS** (App Runner o ECS) con el mismo rol de mínimo privilegio.
- **Compra real:** pago, pedidos y stock.

---

## 📫 Más información

- [docs/architecture.md](docs/architecture.md) — diagramas de la arquitectura, del flujo de una pregunta y de la ingesta.
- [docs/decisions.md](docs/decisions.md) — decisiones de arquitectura (ADR).
- [knowledge-base/README.md](knowledge-base/README.md) — formato de las fichas, cómo añadir contenido y fuentes.

---

## 📄 Licencia

[MIT](LICENSE). Proyecto educativo y de portfolio. La tienda, las bodegas y los vinos son ficticios.
