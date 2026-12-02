#!/usr/bin/env bash
# Sincroniza knowledge-base/ con el bucket de documentos y lanza la ingesta de la KB.
#
# Ids y bucket: de las variables de entorno KNOWLEDGE_BASE_ID, DATA_SOURCE_ID,
# DOCS_BUCKET y AWS_REGION (así lo usa GitHub Actions) o, si faltan, de los
# outputs de Terraform de infra/environments/dev.
#
# Uso: scripts/sync-kb.sh [--no-wait]
set -euo pipefail

# shellcheck source-path=SCRIPTDIR source=lib/common.sh
source "$(dirname "${BASH_SOURCE[0]}")/lib/common.sh"

WAIT=1
for arg in "$@"; do
  case "$arg" in
    --no-wait) WAIT=0 ;;
    -h | --help)
      sed -n '2,9p' "$0"
      exit 0
      ;;
    *) die "Opción desconocida: $arg" ;;
  esac
done

require_commands aws
PYTHON="$(find_python)" || die "Falta Python 3.10 o superior (con PyYAML) para validar la base de conocimiento."

# Se sube la versión que prepara validate-kb.py --build-dir: sin el YAML y con un
# resumen en lenguaje natural delante (nombre, precio, maridaje), que mejora la búsqueda.
step "Validando la base de conocimiento y preparando la versión indexable"
BUILD_DIR="$(mktemp -d)"
trap 'rm -rf "$BUILD_DIR"' EXIT
"$PYTHON" "$REPO_ROOT/scripts/validate-kb.py" --write-metadata --build-dir "$BUILD_DIR"

step "Leyendo la configuración"
if [[ -z "${KNOWLEDGE_BASE_ID:-}" || -z "${DATA_SOURCE_ID:-}" || -z "${DOCS_BUCKET:-}" ]]; then
  require_commands terraform
  info "Tomando los ids de los outputs de Terraform"
  KNOWLEDGE_BASE_ID="${KNOWLEDGE_BASE_ID:-$(tf_output knowledge_base_id)}"
  DATA_SOURCE_ID="${DATA_SOURCE_ID:-$(tf_output data_source_id)}"
  DOCS_BUCKET="${DOCS_BUCKET:-$(tf_output docs_bucket_name)}"
  AWS_REGION="${AWS_REGION:-$(tf_output region)}"
fi
AWS_REGION="${AWS_REGION:-eu-west-1}"
export AWS_REGION
info "Knowledge Base: $KNOWLEDGE_BASE_ID · data source: $DATA_SOURCE_ID"
info "Bucket: s3://$DOCS_BUCKET · región: $AWS_REGION"

step "Sincronizando documentos con S3"
for prefix in wines guides store; do
  aws s3 sync "$BUILD_DIR/$prefix/" "s3://$DOCS_BUCKET/$prefix/" \
    --delete \
    --exclude "*" \
    --include "*.md" \
    --include "*.md.metadata.json" \
    --only-show-errors
  ok "$prefix/ sincronizado"
done

step "Lanzando la ingesta"
JOB_ID="$(aws bedrock-agent start-ingestion-job \
  --knowledge-base-id "$KNOWLEDGE_BASE_ID" \
  --data-source-id "$DATA_SOURCE_ID" \
  --query 'ingestionJob.ingestionJobId' \
  --output text)"
info "Ingestion job: $JOB_ID"

if [[ "$WAIT" == "0" ]]; then
  ok "Ingesta lanzada (sin esperar a que termine)."
  exit 0
fi

info "Esperando a que termine (puede tardar uno o dos minutos)…"
STATUS=""
for _ in $(seq 1 90); do
  STATUS="$(aws bedrock-agent get-ingestion-job \
    --knowledge-base-id "$KNOWLEDGE_BASE_ID" \
    --data-source-id "$DATA_SOURCE_ID" \
    --ingestion-job-id "$JOB_ID" \
    --query 'ingestionJob.status' \
    --output text)"
  case "$STATUS" in
    COMPLETE | FAILED | STOPPED) break ;;
  esac
  printf '  estado: %s\n' "$STATUS"
  sleep 10
done

aws bedrock-agent get-ingestion-job \
  --knowledge-base-id "$KNOWLEDGE_BASE_ID" \
  --data-source-id "$DATA_SOURCE_ID" \
  --ingestion-job-id "$JOB_ID" \
  --query 'ingestionJob.statistics' \
  --output table

case "$STATUS" in
  COMPLETE)
    ok "Ingesta completada."
    ;;
  FAILED | STOPPED)
    aws bedrock-agent get-ingestion-job \
      --knowledge-base-id "$KNOWLEDGE_BASE_ID" \
      --data-source-id "$DATA_SOURCE_ID" \
      --ingestion-job-id "$JOB_ID" \
      --query 'ingestionJob.failureReasons' \
      --output text >&2 || true
    die "La ingesta ha terminado en estado $STATUS."
    ;;
  *)
    die "La ingesta sigue en estado '$STATUS' tras 15 minutos. Revísala en la consola de Bedrock."
    ;;
esac
