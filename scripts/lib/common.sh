#!/usr/bin/env bash
# Funciones comunes de los scripts de Envero. Se carga con `source`.

# Raíz del repositorio y rutas habituales.
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
TF_DEV_DIR="$REPO_ROOT/infra/environments/dev"
TF_BOOTSTRAP_DIR="$REPO_ROOT/infra/bootstrap"
KB_DIR="$REPO_ROOT/knowledge-base"
PROJECT_NAME="bedrock-rag-sommelier"
APP_PROFILE="envero-app"
export REPO_ROOT TF_DEV_DIR TF_BOOTSTRAP_DIR KB_DIR PROJECT_NAME APP_PROFILE

# Colores solo si la salida es una terminal.
if [[ -t 1 ]]; then
  C_RESET=$'\033[0m'; C_BOLD=$'\033[1m'; C_BLUE=$'\033[34m'
  C_GREEN=$'\033[32m'; C_YELLOW=$'\033[33m'; C_RED=$'\033[31m'; C_WINE=$'\033[35m'
else
  C_RESET=""; C_BOLD=""; C_BLUE=""; C_GREEN=""; C_YELLOW=""; C_RED=""; C_WINE=""
fi

step()  { printf '\n%s==> %s%s\n' "${C_BOLD}${C_WINE}" "$*" "${C_RESET}"; }
info()  { printf '%s•%s %s\n' "${C_BLUE}" "${C_RESET}" "$*"; }
ok()    { printf '%s✓%s %s\n' "${C_GREEN}" "${C_RESET}" "$*"; }
warn()  { printf '%s!%s %s\n' "${C_YELLOW}" "${C_RESET}" "$*" >&2; }
error() { printf '%s✗ %s%s\n' "${C_RED}" "$*" "${C_RESET}" >&2; }
die()   { error "$*"; exit 1; }

# Comprueba que existan los comandos indicados.
require_commands() {
  local missing=()
  for cmd in "$@"; do
    command -v "$cmd" >/dev/null 2>&1 || missing+=("$cmd")
  done
  if ((${#missing[@]})); then
    die "Faltan dependencias: ${missing[*]}. Instálalas y vuelve a intentarlo."
  fi
}

# Intérprete de Python 3 disponible (python3, python o el lanzador py de Windows).
find_python() {
  local candidate
  for candidate in python3 python py; do
    if command -v "$candidate" >/dev/null 2>&1 \
      && "$candidate" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)' >/dev/null 2>&1; then
      echo "$candidate"
      return 0
    fi
  done
  return 1
}

# Pregunta sí/no. Uso: confirm "¿Seguimos?" [s|n] (valor por defecto).
confirm() {
  local prompt="$1" default="${2:-n}" answer hint="[s/N]"
  [[ "$default" == "s" ]] && hint="[S/n]"
  if [[ "${ASSUME_YES:-0}" == "1" ]]; then
    return 0
  fi
  read -r -p "$prompt $hint " answer || true
  answer="${answer:-$default}"
  [[ "$answer" =~ ^[sSyY]$ ]]
}

# Lee un output de Terraform del entorno dev (requiere `terraform init` hecho).
tf_output() {
  terraform -chdir="$TF_DEV_DIR" output -raw "$1"
}
