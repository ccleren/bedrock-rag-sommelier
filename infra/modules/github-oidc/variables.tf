variable "name_prefix" {
  description = "Prefijo de los nombres."
  type        = string
}

variable "github_owner" {
  description = "Usuario u organización de GitHub dueña del repositorio."
  type        = string
}

variable "github_repo" {
  description = "Nombre del repositorio."
  type        = string
  default     = "bedrock-rag-sommelier"
}

variable "create_oidc_provider" {
  description = "Crear el proveedor OIDC de GitHub (false si ya existe en la cuenta)."
  type        = bool
  default     = true
}

variable "existing_oidc_provider_arn" {
  description = "ARN del proveedor OIDC existente cuando create_oidc_provider = false."
  type        = string
  default     = ""

  validation {
    condition     = var.create_oidc_provider || length(var.existing_oidc_provider_arn) > 0
    error_message = "Si create_oidc_provider = false, indica existing_oidc_provider_arn."
  }
}

variable "docs_bucket_arn" {
  description = "ARN del bucket de documentos de la KB."
  type        = string
}

variable "knowledge_base_arn" {
  description = "ARN de la Knowledge Base."
  type        = string
}

variable "state_bucket_name" {
  description = "Bucket del estado remoto de Terraform."
  type        = string
}

variable "state_key" {
  description = "Clave del estado del entorno en el bucket."
  type        = string
}
