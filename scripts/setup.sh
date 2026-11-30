#!/usr/bin/env bash
# Levanta Envero de principio a fin: infraestructura (Terraform), perfil de AWS
# para la app, .env, ingesta de la base de conocimiento y contenedores.
#
# Nunca pide ni guarda claves de AWS: usa un perfil existente (CLI o SSO) para
# administrar y crea el perfil envero-app, que asume el rol app-runtime.
#
# Uso: scripts/setup.sh [--profile NOMBRE] [--yes]
#   --profile  perfil de AWS de administración (por defecto: default)
#   --yes      no pide confirmaciones (terraform apply incluido)
set -euo pipefail

# shellcheck source-path=SCRIPTDIR source=lib/common.sh
source "$(dirname "${BASH_SOURCE[0]}")/lib/common.sh"

ADMIN_PROFILE=""
ASSUME_YES=0
while (($#)); do
  case "$1" in
    --profile)
      ADMIN_PROFILE="${2:-}"
      shift 2
      ;;
    --yes | -y)
      ASSUME_YES=1
      shift
      ;;
    -h | --help)
      sed -n '2,10p' "$0"
      exit 0
      ;;
    *) die "Opción desconocida: $1" ;;
  esac
done
export ASSUME_YES
APPROVE=()
[[ "$ASSUME_YES" == "1" ]] && APPROVE=(-auto-approve)

printf '%sEnvero · Vinos con criterio%s — puesta en marcha\n' "${C_BOLD}" "${C_RESET}"

# 1. Dependencias -------------------------------------------------------------
step "1/9 Comprobando dependencias"
require_commands aws terraform docker jq
docker compose version >/dev/null 2>&1 || die "Falta el plugin 'docker compose' (Docker Compose v2)."
docker info >/dev/null 2>&1 || die "Docker no está en marcha. Arranca Docker Desktop o el servicio de Docker."
PYTHON="$(find_python)" || die "Falta Python 3.10 o superior."
"$PYTHON" -c 'import yaml' 2>/dev/null || die "Falta PyYAML: $PYTHON -m pip install pyyaml"
ok "aws, terraform, docker compose, jq y $PYTHON disponibles"

# 2. Perfil de administración ---------------------------------------------------
step "2/9 Perfil de AWS de administración"
if [[ -z "$ADMIN_PROFILE" ]]; then
  if [[ "$ASSUME_YES" == "1" ]]; then
    ADMIN_PROFILE="default"
  else
    read -r -p "Perfil de AWS con permisos de administración [default]: " ADMIN_PROFILE || true
    ADMIN_PROFILE="${ADMIN_PROFILE:-default}"
  fi
fi
export AWS_PROFILE="$ADMIN_PROFILE"
if ! IDENTITY="$(aws sts get-caller-identity --output json 2>/dev/null)"; then
  die "El perfil '$ADMIN_PROFILE' no tiene credenciales válidas. Si usa SSO: aws sso login --profile $ADMIN_PROFILE"
fi
ACCOUNT_ID="$(jq -r .Account <<<"$IDENTITY")"
ok "Perfil '$ADMIN_PROFILE' · cuenta $ACCOUNT_ID · $(jq -r .Arn <<<"$IDENTITY")"

# 3. Estado remoto (bootstrap) ----------------------------------------------------
step "3/9 Estado remoto de Terraform"
BACKEND_HCL="$TF_DEV_DIR/backend.hcl"
if [[ ! -f "$BACKEND_HCL" ]]; then
  warn "No existe infra/environments/dev/backend.hcl (estado remoto sin configurar)."
  confirm "¿Creo ahora el bucket de estado con infra/bootstrap?" s \
    || die "Sin estado remoto no se puede continuar."
  terraform -chdir="$TF_BOOTSTRAP_DIR" init -input=false
  terraform -chdir="$TF_BOOTSTRAP_DIR" apply -input=false ${APPROVE[@]+"${APPROVE[@]}"}
  terraform -chdir="$TF_BOOTSTRAP_DIR" output -raw backend_hcl >"$BACKEND_HCL"
  ok "Bucket de estado creado; configuración en backend.hcl"
fi
STATE_BUCKET="$(sed -n 's/^bucket *= *"\(.*\)"/\1/p' "$BACKEND_HCL")"
[[ -n "$STATE_BUCKET" ]] || die "No encuentro 'bucket' en $BACKEND_HCL."
aws s3api head-bucket --bucket "$STATE_BUCKET" >/dev/null 2>&1 \
  || die "El bucket de estado '$STATE_BUCKET' no existe o no es accesible con este perfil."
ok "Estado remoto: s3://$STATE_BUCKET"

# 4. Variables de Terraform --------------------------------------------------------
step "4/9 Variables de Terraform"
TFVARS="$TF_DEV_DIR/terraform.tfvars"
if [[ ! -f "$TFVARS" ]]; then
  cp "$TF_DEV_DIR/terraform.tfvars.example" "$TFVARS"
  sed -i.bak "s|^tf_state_bucket *=.*|tf_state_bucket = \"$STATE_BUCKET\"|" "$TFVARS" && rm -f "$TFVARS.bak"
  warn "He creado infra/environments/dev/terraform.tfvars a partir del ejemplo."
  warn "Edítalo y pon tu email (budget_email) y tu usuario de GitHub (github_owner)."
  if [[ "$ASSUME_YES" == "1" ]]; then
    die "Edita terraform.tfvars y vuelve a ejecutar el script."
  fi
  read -r -p "Pulsa Intro cuando lo hayas guardado… " _ || true
fi
if grep -qE 'tu-correo@example\.com|tu-usuario-de-github' "$TFVARS"; then
  die "terraform.tfvars aún tiene valores de ejemplo (budget_email o github_owner)."
fi
ok "terraform.tfvars listo"

# 5. Terraform -----------------------------------------------------------------------
step "5/9 Desplegando la infraestructura"
terraform -chdir="$TF_DEV_DIR" init -input=false -backend-config=backend.hcl
terraform -chdir="$TF_DEV_DIR" apply -input=false ${APPROVE[@]+"${APPROVE[@]}"}
REGION="$(tf_output region)"
ROLE_ARN="$(tf_output app_runtime_role_arn)"
KB_ID="$(tf_output knowledge_base_id)"
MODEL_ARN="$(tf_output generation_model_arn)"
ok "Knowledge Base $KB_ID en $REGION"

# 6. Perfil de la app -------------------------------------------------------------------
step "6/9 Perfil de AWS '$APP_PROFILE' para la app"
info "Asume el rol $ROLE_ARN usando '$ADMIN_PROFILE' como perfil de origen."
if confirm "¿Creo o actualizo el perfil '$APP_PROFILE' en ~/.aws/config?" s; then
  aws configure set role_arn "$ROLE_ARN" --profile "$APP_PROFILE"
  aws configure set source_profile "$ADMIN_PROFILE" --profile "$APP_PROFILE"
  aws configure set region "$REGION" --profile "$APP_PROFILE"
  aws configure set role_session_name envero-backend --profile "$APP_PROFILE"
  ok "Perfil '$APP_PROFILE' configurado"
else
  warn "No he tocado ~/.aws/config: el backend necesita un perfil '$APP_PROFILE' que asuma $ROLE_ARN."
fi

# 7. .env ------------------------------------------------------------------------------
step "7/9 Generando .env"
cat >"$REPO_ROOT/.env" <<EOF
# Generado por scripts/setup.sh a partir de los outputs de Terraform. No lo versiones.
AWS_REGION=$REGION
AWS_PROFILE=$APP_PROFILE
KNOWLEDGE_BASE_ID=$KB_ID
GENERATION_MODEL_ARN=$MODEL_ARN
KB_NUMBER_OF_RESULTS=6
CHAT_MAX_MESSAGE_CHARS=500
CHAT_RATE_LIMIT_PER_MINUTE=10
LOG_LEVEL=INFO
EOF
ok ".env escrito (sin claves de AWS)"

# 8. Base de conocimiento ----------------------------------------------------------------
step "8/9 Sincronizando la base de conocimiento"
"$REPO_ROOT/scripts/sync-kb.sh"

# 9. Contenedores ----------------------------------------------------------------------------
step "9/9 Levantando la aplicación"
(cd "$REPO_ROOT" && docker compose up -d --build --wait)
ok "Contenedores en marcha y sanos"

printf '\n%sListo.%s Abre %shttp://localhost:8080%s\n' "${C_GREEN}${C_BOLD}" "${C_RESET}" "${C_BOLD}" "${C_RESET}"
info "Logs del backend: docker compose logs -f backend"
info "Con SSO, si caduca la sesión: aws sso login --profile $ADMIN_PROFILE"

# Variables del repositorio para los workflows (no son secretos).
printf '\n%sGitHub Actions%s — variables del repositorio (con la CLI gh, desde la raíz del repo):\n' "${C_BOLD}" "${C_RESET}"
cat <<EOF
  gh variable set AWS_REGION --body "$REGION"
  gh variable set TF_STATE_BUCKET --body "$STATE_BUCKET"
  gh variable set AWS_TF_PLAN_ROLE_ARN --body "$(tf_output gha_terraform_plan_role_arn)"
  gh variable set AWS_KB_SYNC_ROLE_ARN --body "$(tf_output gha_kb_sync_role_arn)"
  gh variable set KNOWLEDGE_BASE_ID --body "$KB_ID"
  gh variable set DATA_SOURCE_ID --body "$(tf_output data_source_id)"
  gh variable set DOCS_BUCKET --body "$(tf_output docs_bucket_name)"
  gh variable set APP_TRUSTED_PRINCIPAL_ARNS --body '$(terraform -chdir="$TF_DEV_DIR" output -json app_trusted_principal_arns)'
  gh secret set BUDGET_EMAIL   # pega tu email cuando lo pida
EOF
