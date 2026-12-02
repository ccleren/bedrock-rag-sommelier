variable "region" {
  description = "Región AWS (debe tener Bedrock Knowledge Bases, S3 Vectors y Titan Embeddings V2)."
  type        = string
  default     = "eu-west-1"
}

variable "environment" {
  description = "Nombre del entorno."
  type        = string
  default     = "dev"
}

variable "embedding_model_id" {
  description = "Modelo de embeddings."
  type        = string
  default     = "amazon.titan-embed-text-v2:0"
}

variable "generation_inference_profile_id" {
  description = "Inference profile del modelo de generación (comprobar con `aws bedrock list-inference-profiles`)."
  type        = string
  default     = "eu.amazon.nova-2-lite-v1:0"
}

variable "app_trusted_principal_arns" {
  description = "ARNs que pueden asumir el rol app-runtime. Vacío = quien ejecuta Terraform."
  type        = list(string)
  default     = []
}

variable "github_owner" {
  description = "Usuario u organización de GitHub dueña del repositorio."
  type        = string
}

variable "github_repo" {
  description = "Nombre del repositorio en GitHub."
  type        = string
  default     = "bedrock-rag-sommelier"
}

variable "create_github_oidc_provider" {
  description = "Crear el proveedor OIDC de GitHub (false si ya existe en la cuenta)."
  type        = bool
  default     = true
}

variable "existing_github_oidc_provider_arn" {
  description = "ARN del proveedor OIDC existente, si create_github_oidc_provider = false."
  type        = string
  default     = ""
}

variable "tf_state_bucket" {
  description = "Bucket del estado remoto (output state_bucket_name del bootstrap)."
  type        = string
}

variable "budget_email" {
  description = "Email que recibe los avisos de AWS Budgets."
  type        = string
}

variable "budget_limit_usd" {
  description = "Límite mensual del presupuesto (USD)."
  type        = number
  default     = 5
}
