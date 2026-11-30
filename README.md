# Envero · Vinos con criterio

Tienda online de vinos españoles **ficticia** con un **sumiller virtual** basado en RAG sobre **Amazon Bedrock Knowledge Bases** y **Amazon S3 Vectors**. El sumiller recomienda **solo vinos del catálogo** según el plato, la ocasión y el presupuesto, resuelve dudas sobre el mundo del vino y la tienda, y **cita las fuentes** de cada respuesta.

> Proyecto de portfolio basado en un ejercicio de formación. La tienda, las bodegas y los vinos son ficticios.

![Portada de Envero](docs/img/portada.png)

| Catálogo | Ficha de vino | Móvil |
|---|---|---|
| ![Catálogo con filtros](docs/img/catalogo.png) | ![Ficha de vino](docs/img/ficha.png) | ![Ficha en móvil](docs/img/movil-ficha.png) |

> El nombre: el *envero* es el momento en que la uva cambia de color y empieza a madurar. El logo es un racimo con uvas verdes arriba y moradas abajo.

## Qué es y por qué

- Una **tienda completa**:
  - verificación de edad;
  - catálogo con filtros por tipo, D.O., uva y precio, y búsqueda sin distinguir tildes;
  - fichas de vino con una botella ilustrada en SVG;
  - guías del vino y cesta de demostración.
- Un **sumiller RAG** en un panel lateral:
  - responde breve, como en un chat;
  - muestra como tarjetas los vinos recomendados y enlaza las fichas, guías y políticas que ha usado;
  - si preguntas desde una ficha, sabe de qué vino hablas.
- **Una sola fuente de verdad**: el catálogo, las guías y las políticas son ficheros Markdown en `knowledge-base/`. El backend los lee para la tienda y la Knowledge Base los indexa para el sumiller.
- **Coste casi cero**: no hay nada que facture por hora (ver [Costes](#costes)).

## Arquitectura

```mermaid
flowchart LR
  subgraph local["Local · docker compose"]
    B["Navegador"] -->|":8080"| N["nginx<br/>frontend estático"]
    N -->|"/api/*"| A["FastAPI<br/>(sin puertos publicados)"]
    K[("knowledge-base/<br/>:ro")] --> A
  end
  subgraph aws["AWS eu-west-1 · Terraform"]
    R["Bedrock<br/>RetrieveAndGenerate"] --> KB["Knowledge Base"]
    KB --> E["Titan Embeddings V2"]
    KB --> V[("S3 Vectors")]
    R --> L["Nova Lite<br/>(inference profile EU)"]
    S3[("S3 documentos")] -.->|ingesta| KB
  end
  A -->|"rol app-runtime<br/>(AssumeRole)"| R
```

El flujo completo de una pregunta y de la ingesta está en [`docs/architecture.md`](docs/architecture.md), y las decisiones, en [`docs/decisions.md`](docs/decisions.md).

### Servicios de AWS

| Servicio | Uso |
|---|---|
| Amazon Bedrock Knowledge Bases | Recuperación y generación (`RetrieveAndGenerate`) con citas |
| Amazon S3 Vectors | Almacén vectorial: bucket vectorial e índice de 1024 dimensiones |
| Amazon Titan Text Embeddings V2 | Embeddings multilingües |
| Amazon Nova Lite | Generación, a través del *inference profile* EU `eu.amazon.nova-lite-v1:0` |
| Amazon S3 | Documentos de la Knowledge Base y estado de Terraform |
| AWS IAM + STS | Roles de mínimo privilegio (KB, `app-runtime`) y OIDC para GitHub Actions |
| AWS Budgets | Alarma de gasto mensual (5 USD por defecto) |

## Mejoras respecto al ejercicio original

| Ejercicio original | Este proyecto |
|---|---|
| Claves de AWS estáticas en `.env`, pedidas por teclado | Ninguna clave: un perfil de AWS asume el rol `app-runtime`, con `~/.aws` en solo lectura |
| Sin `.dockerignore`: el `.env` con claves acababa en la imagen | `.dockerignore` en cada servicio; ningún secreto en el contexto de build |
| KB, rol y vector store creados a mano en la consola | Todo en Terraform con estado remoto |
| Limpieza manual que dejaba recursos huérfanos | `terraform destroy` y `scripts/destroy.sh` |
| Ingesta manual desde la consola | `scripts/sync-kb.sh` y el workflow `kb-sync.yml` |
| Catálogo duplicado en el código y en los documentos | Una sola fuente: `knowledge-base/**/*.md` |
| Titan G1 y Claude 3 Sonnet | Titan Text Embeddings V2 y Nova Lite |
| Prompt por defecto, precios en formato inglés | Prompt propio en español, con formato `14,50 €` y venta responsable |
| XSS con `innerHTML` | Renderizado con nodos DOM y `textContent` |
| CSP casi vacía y CDNs | CSP `'self'` estricta; fuentes e imágenes autoalojadas |
| CORS `*` con credenciales | Mismo origen vía proxy nginx, sin CORS |
| Respuestas simuladas cuando fallaba Bedrock | Error explícito; en el log, la causa |
| `/api/test*` exponían el ID de la KB y la región | Solo `/api/health`, sin datos internos |
| `--reload` en producción, dependencias de 2023 | Imagen limpia, no root, con healthcheck y dependencias fijadas |
| Volúmenes que pisaban la imagen | Compose "de producción" y override opcional para desarrollo |
| ID de cuenta y ARNs reales versionados | Ningún identificador real en el repo: todo sale de los outputs de Terraform a un `.env` ignorado |
| README que describía carpetas inexistentes | README fiel a lo que hay |
| Sin protección de costes | Mensajes de 500 caracteres como máximo, *rate limit* y AWS Budgets |
| Sin citas en la interfaz | Fuentes enlazadas y vinos recomendados como tarjetas |

## Contexto real, productos ficticios

- **Real y verificable** (`knowledge-base/guides/`): denominaciones de origen, uvas, elaboración, envejecimiento, tipos de jerez, espumosos, servicio, conservación, maridajes y glosario de cata. Son textos básicos, redactados con palabras propias a partir de fuentes oficiales.
- **Ficticio pero verosímil** (`wines/`, `store/`): 24 vinos de 16 denominaciones (entre 7,50 € y 38 €), sus bodegas y las políticas de la tienda. Cada vino es coherente con su D.O., su uva y su crianza, y los nombres se han comprobado frente a marcas conocidas.

Así el sumiller responde con rigor sobre el vino y solo vende lo que existe. Las fuentes consultadas están en [`knowledge-base/README.md`](knowledge-base/README.md).

## Puesta en marcha

### Requisitos

- Una cuenta de AWS y un perfil de la AWS CLI v2 con permisos de administración (credenciales normales o IAM Identity Center/SSO).
- Terraform ≥ 1.10.
- Docker con Docker Compose v2.
- `jq`.
- Python ≥ 3.10 con PyYAML (`pip install pyyaml`).
- Bash. En Windows, Git Bash o WSL.

### Todo en uno

```bash
./scripts/setup.sh --profile mi-perfil-admin
```

El script nunca pide ni guarda claves de AWS. Hace lo siguiente:

1. Comprueba las dependencias y las credenciales del perfil de administración.
2. Si no existe el estado remoto, ofrece crearlo con `infra/bootstrap` y genera `backend.hcl`.
3. Crea `infra/environments/dev/terraform.tfvars` a partir del ejemplo y te pide que rellenes el email del presupuesto y tu usuario de GitHub.
4. Ejecuta `terraform init` y `terraform apply`.
5. Crea el perfil `envero-app` en `~/.aws/config` (pide confirmación antes de tocar el fichero). Este perfil asume el rol `app-runtime`.
6. Genera `.env` con los outputs de Terraform.
7. Sincroniza la base de conocimiento y espera a que la ingesta termine.
8. Ejecuta `docker compose up -d --build --wait`.

Después abre **http://localhost:8080**.

> **Con IAM Identity Center (SSO)**: `~/.aws` se monta en el contenedor en solo lectura, así que inicia la sesión **en el host** antes de levantar los contenedores (`aws sso login --profile mi-perfil-admin`). Cuando caduque, repite el login y reinicia el backend: `docker compose restart backend`.

### Sin AWS

`docker compose up --build` funciona aunque no exista `.env`: la tienda y el catálogo funcionan, y el sumiller responde con un aviso de que no está configurado (503).

### Desarrollo

```bash
cp docker-compose.override.yml.example docker-compose.override.yml
docker compose up --build
```

Este modo monta el código, activa la recarga automática, publica el backend en `:8000` y la documentación de la API en `http://localhost:8000/api/docs`.

Tests y lint del backend:

```bash
cd app/backend
python -m venv .venv && source .venv/bin/activate   # en Windows: .venv\Scripts\activate
pip install -e ".[dev]"
pytest && ruff check . && ruff format --check .
```

## Cómo añadir un vino

1. Crea `knowledge-base/wines/<id>.md` copiando una ficha parecida. El formato está en [`knowledge-base/README.md`](knowledge-base/README.md).
2. Valida la ficha y genera los metadatos: `python scripts/validate-kb.py --write-metadata`.
3. Haz commit y push a `main`. El workflow `kb-sync.yml` sincroniza S3 y lanza la ingesta. En local, también puedes ejecutar `./scripts/sync-kb.sh`.

El backend lee `knowledge-base/` al arrancar: reinicia el contenedor (`docker compose restart backend`) para ver el vino en el catálogo.

## CI/CD

| Workflow | Disparo | Qué hace |
|---|---|---|
| `ci.yml` | Push y PR | `ruff` y `pytest`; `validate-kb.py`; `hadolint` y `docker build`; `terraform fmt`/`validate` sin backend y `tflint`; `shellcheck` |
| `terraform-plan.yml` | PR que toque `infra/**` | OIDC con un rol de solo lectura; `terraform plan` comentado en la PR |
| `kb-sync.yml` | Push a `main` en `knowledge-base/**`, o a mano | OIDC con el rol `gha-kb-sync`; `scripts/sync-kb.sh` hasta `COMPLETE` o `FAILED` |
| `images.yml` | Push a `main` en `app/**` | Imágenes multiarquitectura en GHCR con las etiquetas `latest` y el SHA del commit |

- **Autenticación**: en AWS, solo con OIDC.
- **Configuración**: los ARNs y los ids van como *variables* del repositorio (no son secretos), y `setup.sh` imprime al final los comandos `gh variable set …`. El email del presupuesto va como secreto (`BUDGET_EMAIL`).
- **Sin AWS configurado**: los workflows que dependen de AWS se omiten, en lugar de fallar.
- **`terraform apply`**: no se automatiza ([ADR-07](docs/decisions.md#adr-07--terraform-apply-manual-no-en-ci)).

## Costes

No hay **ningún coste fijo por hora**: ni OpenSearch Serverless, ni balanceador, ni NAT, ni instancias. La app corre en tu máquina, y en AWS solo se paga por uso.

| Concepto | Con uso de demostración |
|---|---|
| S3 Vectors (unos cientos de vectores) | Céntimos al mes |
| S3 (documentos y estado) | Céntimos |
| Embeddings Titan V2 (ingestas de ~60 documentos) | Céntimos por ingesta |
| Nova Lite (cientos de preguntas) | De céntimos a pocos dólares |
| **Total esperado** | **< 1–2 USD/mes**, con una alarma de AWS Budgets a 5 USD |

Son cifras orientativas: compruébalas en las páginas de precios de AWS.

## Limpieza

```bash
./scripts/destroy.sh --profile mi-perfil-admin         # contenedores y todo el entorno dev
./scripts/destroy.sh --profile mi-perfil-admin --all   # además, el bucket de estado (bootstrap)
```

El script pide que escribas el nombre del proyecto para confirmar, y ofrece borrar el perfil `envero-app` y el `.env`.

Los buckets de documentos y vectorial se crean con `force_destroy = true`: es un entorno de demostración y su contenido sale del repositorio.

## Estructura del repositorio

```
├── app/
│   ├── backend/            API FastAPI (catálogo, sumiller, rate limit) + tests
│   └── frontend/           nginx.conf + public/ (HTML, CSS, JS, fuentes, logo, fotos)
├── knowledge-base/         Fichas de vino, guías y políticas (Markdown + metadatos)
├── infra/
│   ├── bootstrap/          Bucket del estado remoto de Terraform
│   ├── environments/dev/   Entorno dev (une los módulos)
│   └── modules/            knowledge-base · app-access · github-oidc · budget
├── scripts/                setup.sh · sync-kb.sh · destroy.sh · validate-kb.py
├── docs/                   architecture.md · decisions.md · mockup/ · img/
├── .github/workflows/      ci · terraform-plan · kb-sync · images
├── docker-compose.yml
├── docker-compose.override.yml.example
└── SPEC.md                 Especificación del proyecto
```

## Créditos

- **Tipografías**: [Fraunces](https://github.com/undercasetype/Fraunces) e [Inter](https://github.com/rsms/inter), con licencia SIL Open Font License 1.1. Están autoalojadas, con su licencia en [`app/frontend/public/fonts/OFL.txt`](app/frontend/public/fonts/OFL.txt).
- **Fotos de ambiente**: de [Unsplash](https://unsplash.com). Los autores se listan en [`app/frontend/public/img/photos/CREDITS.md`](app/frontend/public/img/photos/CREDITS.md). Mientras falten, la web muestra un *placeholder* neutro.
- **Fuentes del contenido real**: Consejos Reguladores, pliegos de condiciones y normativa, listados en [`knowledge-base/README.md`](knowledge-base/README.md).
- **Botellas**: SVG generados a partir de cada ficha. No se usan fotos, etiquetas ni logos de bodegas reales.

## Mejoras futuras

- **Bedrock Guardrails** como capa extra de filtrado (temas fuera de ámbito y contenido sensible).
- **Reranking** de los resultados recuperados.
- **Búsqueda híbrida** y **filtrado por metadatos** en la recuperación (por ejemplo, por precio o tipo).
- **Historial de conversación** entre mensajes (sesiones de `RetrieveAndGenerate`).
- **Desplegar la app en AWS** (por ejemplo, App Runner o ECS) con el mismo rol de mínimo privilegio.
- **Compra real**: pago, pedidos y stock. Hoy la cesta es una demostración en memoria.
