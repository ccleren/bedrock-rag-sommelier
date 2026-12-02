variable "name_prefix" {
  description = "Prefijo de los nombres."
  type        = string
}

variable "knowledge_base_arn" {
  description = "ARN de la Knowledge Base que consulta el backend."
  type        = string
}

variable "inference_profile_id" {
  description = "ID del inference profile del modelo de generación."
  type        = string
  default     = "eu.amazon.nova-2-lite-v1:0"
}

variable "trusted_principal_arns" {
  description = "ARNs (roles o usuarios IAM) que pueden asumir el rol. Vacío = el principal que ejecuta Terraform."
  type        = list(string)
  default     = []
}
