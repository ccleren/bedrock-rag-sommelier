variable "region" {
  description = "Región AWS del bucket de estado."
  type        = string
  default     = "eu-west-1"
}

variable "project" {
  description = "Valor de la etiqueta Project."
  type        = string
  default     = "bedrock-rag-sommelier"
}

variable "name_prefix" {
  description = "Prefijo del nombre del bucket de estado."
  type        = string
  default     = "envero-sommelier"
}
