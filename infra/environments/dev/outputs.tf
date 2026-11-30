# Estos outputs alimentan el .env del backend (scripts/setup.sh), scripts/sync-kb.sh
# y las variables del repositorio en GitHub. Ninguno es secreto.

output "region" {
  value = module.knowledge_base.region
}

output "knowledge_base_id" {
  value = module.knowledge_base.knowledge_base_id
}

output "data_source_id" {
  value = module.knowledge_base.data_source_id
}

output "docs_bucket_name" {
  value = module.knowledge_base.docs_bucket_name
}

output "app_runtime_role_arn" {
  value = module.app_access.app_runtime_role_arn
}

output "generation_model_arn" {
  value = module.app_access.generation_model_arn
}

# En CI, terraform plan se ejecuta con otro rol: pasa este valor en la variable
# APP_TRUSTED_PRINCIPAL_ARNS del repo para que el plan no proponga cambiar la confianza.
output "app_trusted_principal_arns" {
  value = module.app_access.trusted_principal_arns
}

output "gha_kb_sync_role_arn" {
  value = module.github_oidc.kb_sync_role_arn
}

output "gha_terraform_plan_role_arn" {
  value = module.github_oidc.terraform_plan_role_arn
}
