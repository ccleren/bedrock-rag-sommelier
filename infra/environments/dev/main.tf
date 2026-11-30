locals {
  name_prefix = "envero-sommelier-${var.environment}"
  # Debe coincidir con la clave de backend.tf.
  state_key = "bedrock-rag-sommelier/${var.environment}/terraform.tfstate"
}

# Sufijo para los nombres que deben ser únicos globalmente (buckets).
resource "random_id" "suffix" {
  byte_length = 4
}

module "knowledge_base" {
  source = "../../modules/knowledge-base"

  name_prefix        = local.name_prefix
  name_suffix        = random_id.suffix.hex
  embedding_model_id = var.embedding_model_id
}

module "app_access" {
  source = "../../modules/app-access"

  name_prefix            = local.name_prefix
  knowledge_base_arn     = module.knowledge_base.knowledge_base_arn
  inference_profile_id   = var.generation_inference_profile_id
  trusted_principal_arns = var.app_trusted_principal_arns
}

module "github_oidc" {
  source = "../../modules/github-oidc"

  name_prefix                = local.name_prefix
  github_owner               = var.github_owner
  github_repo                = var.github_repo
  create_oidc_provider       = var.create_github_oidc_provider
  existing_oidc_provider_arn = var.existing_github_oidc_provider_arn
  docs_bucket_arn            = module.knowledge_base.docs_bucket_arn
  knowledge_base_arn         = module.knowledge_base.knowledge_base_arn
  state_bucket_name          = var.tf_state_bucket
  state_key                  = local.state_key
}

module "budget" {
  source = "../../modules/budget"

  name_prefix = local.name_prefix
  limit_usd   = var.budget_limit_usd
  alert_email = var.budget_email
}
