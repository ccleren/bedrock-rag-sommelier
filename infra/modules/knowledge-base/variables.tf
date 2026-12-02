variable "name_prefix" {
  description = "Prefijo de los nombres (p. ej. envero-sommelier-dev)."
  type        = string
}

variable "name_suffix" {
  description = "Sufijo aleatorio para los nombres que deben ser únicos globalmente."
  type        = string
}

variable "embedding_model_id" {
  description = "Modelo de embeddings de Bedrock."
  type        = string
  default     = "amazon.titan-embed-text-v2:0"
}

variable "embedding_dimensions" {
  description = "Dimensiones de los embeddings (Titan V2 admite 256, 512 o 1024)."
  type        = number
  default     = 1024
}
