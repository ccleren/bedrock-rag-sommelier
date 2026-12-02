#!/usr/bin/env bash
# Elimina todo lo que crea el proyecto: contenedores y recursos de AWS del entorno dev.
# El bucket de estado (bootstrap) se conserva salvo con --all. La confirmación es
# escribir el nombre del proyecto; después, terraform destroy no vuelve a preguntar.
#
# Uso: scripts/destroy.sh [--profile NOMBRE] [--all]
set -euo pipefail

# shellcheck source-path=SCRIPTDIR source=lib/common.sh
source "$(dirname "${BASH_SOURCE[0]}")/lib/common.sh"

ADMIN_PROFILE=""
DESTROY_BOOTSTRAP=0
while (($#)); do
  case "$1" in
    --profile)
      ADMIN_PROFILE="${2:-}"
      shift 2
      ;;
    --all)
      DESTROY_BOOTSTRAP=1
      shift
      ;;
    -h | --help)
      sed -n '2,6p' "$0"
      exit 0
      ;;
    *) die "Opción desconocida: $1" ;;
  esac
done

require_commands aws terraform docker jq

printf '%sEsto borrará la infraestructura de AWS del proyecto%s' "${C_BOLD}${C_RED}" "${C_RESET}"
[[ "$DESTROY_BOOTSTRAP" == "1" ]] && printf '%s, incluido el bucket de estado%s' "${C_BOLD}${C_RED}" "${C_RESET}"
printf '.\n'
read -r -p "Escribe el nombre del proyecto ($PROJECT_NAME) para confirmar: " answer || true
[[ "${answer:-}" == "$PROJECT_NAME" ]] || die "Confirmación incorrecta. No se ha borrado nada."

if [[ -z "$ADMIN_PROFILE" ]]; then
  read -r -p "Perfil de AWS de administración [default]: " ADMIN_PROFILE || true
  ADMIN_PROFILE="${ADMIN_PROFILE:-default}"
fi
export AWS_PROFILE="$ADMIN_PROFILE"
aws sts get-caller-identity >/dev/null 2>&1 \
  || die "El perfil '$ADMIN_PROFILE' no tiene credenciales válidas."

step "Parando los contenedores"
if docker info >/dev/null 2>&1; then
  (cd "$REPO_ROOT" && docker compose down -v --remove-orphans)
  ok "Contenedores eliminados"
else
  warn "Docker no está en marcha: me salto este paso."
fi

step "Destruyendo la infraestructura del entorno dev"
if [[ -f "$TF_DEV_DIR/backend.hcl" ]]; then
  terraform -chdir="$TF_DEV_DIR" init -input=false -backend-config=backend.hcl >/dev/null
  terraform -chdir="$TF_DEV_DIR" destroy -input=false -auto-approve
  ok "Recursos del entorno dev eliminados"
else
  warn "No existe backend.hcl: no hay entorno dev que destruir."
fi

step "Perfil '$APP_PROFILE'"
AWS_CONFIG="${AWS_CONFIG_FILE:-$HOME/.aws/config}"
if [[ -f "$AWS_CONFIG" ]] && grep -q "^\[profile $APP_PROFILE\]" "$AWS_CONFIG"; then
  if confirm "¿Elimino el perfil '$APP_PROFILE' de $AWS_CONFIG? (se guarda una copia .bak)" s; then
    cp "$AWS_CONFIG" "$AWS_CONFIG.bak"
    awk -v section="[profile $APP_PROFILE]" '
      /^\[/ { skip = ($0 == section) }
      !skip { print }
    ' "$AWS_CONFIG.bak" >"$AWS_CONFIG"
    ok "Perfil eliminado (copia en $AWS_CONFIG.bak)"
  fi
else
  info "No hay perfil '$APP_PROFILE' que eliminar."
fi

if [[ -f "$REPO_ROOT/.env" ]] && confirm "¿Borro el fichero .env generado?" s; then
  rm -f "$REPO_ROOT/.env"
  ok ".env eliminado"
fi

if [[ "$DESTROY_BOOTSTRAP" == "1" ]]; then
  step "Destruyendo el bucket de estado (bootstrap)"
  STATE_BUCKET="$(terraform -chdir="$TF_BOOTSTRAP_DIR" output -raw state_bucket_name 2>/dev/null || true)"
  [[ -n "$STATE_BUCKET" ]] || die "No encuentro el estado local de infra/bootstrap."
  info "Vaciando s3://$STATE_BUCKET (todas las versiones)…"
  while :; do
    PAGE="$(aws s3api list-object-versions --bucket "$STATE_BUCKET" --max-items 500 \
      --query '{Objects: [Versions[], DeleteMarkers[]][] | [?Key != null].{Key: Key, VersionId: VersionId}}' \
      --output json)"
    [[ "$(jq '.Objects | length' <<<"$PAGE")" == "0" ]] && break
    aws s3api delete-objects --bucket "$STATE_BUCKET" --delete "$(jq -c '{Objects: .Objects, Quiet: true}' <<<"$PAGE")" >/dev/null
  done
  terraform -chdir="$TF_BOOTSTRAP_DIR" destroy -input=false -auto-approve
  rm -f "$TF_DEV_DIR/backend.hcl"
  ok "Bucket de estado eliminado"
fi

ok "Limpieza terminada."
