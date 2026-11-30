# Envero · Vinos con criterio

> **Estado: en construcción (fase 1 de 8 — esqueleto del repositorio).**
> Este README es provisional y se completará en la fase final. Solo describe lo que existe.

Tienda online de vinos españoles **ficticia** con un **sumiller virtual** basado en RAG sobre
Amazon Bedrock Knowledge Bases y Amazon S3 Vectors. Proyecto de portfolio basado en un ejercicio
de formación.

- **Contexto real, productos ficticios**: denominaciones de origen, uvas, normativa de crianza,
  servicio y maridaje son reales y verificables; bodegas, vinos, precios y políticas de la tienda
  son inventados.
- La aplicación (frontend estático + API FastAPI) se ejecuta en local con `docker compose`.
- En AWS solo vive la parte de IA (bucket de documentos, Knowledge Base y S3 Vectors), creada con
  Terraform.

La especificación completa está en [`SPEC.md`](SPEC.md).

## Estructura (prevista)

```
app/backend/        API FastAPI (Python 3.12)
app/frontend/       HTML + CSS + JS servido por nginx
knowledge-base/     Fichas de vino, guías y políticas en Markdown (fuente única de verdad)
infra/              Terraform: bootstrap, módulos y entorno dev
scripts/            setup, sincronización de la KB, validación y destrucción
docs/               Arquitectura y decisiones (ADR)
.github/workflows/  CI, plan de Terraform, sync de la KB e imágenes
```

Las carpetas vacías contienen un `.gitkeep` que se eliminará a medida que se llenen.
