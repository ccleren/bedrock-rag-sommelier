# Configuración parcial del backend: el bucket (con sufijo aleatorio) y la región
# salen del bootstrap y se pasan con `terraform init -backend-config=backend.hcl`.
# backend.hcl lo genera scripts/setup.sh y está en .gitignore
# (ver backend.hcl.example).
terraform {
  backend "s3" {
    key          = "bedrock-rag-sommelier/dev/terraform.tfstate"
    encrypt      = true
    use_lockfile = true
  }
}
