variable "name_prefix" {
  description = "Prefijo de los nombres."
  type        = string
}

variable "limit_usd" {
  description = "Límite mensual del presupuesto en USD."
  type        = number
  default     = 5
}

variable "thresholds_percent" {
  description = "Umbrales de aviso (% del gasto real sobre el límite)."
  type        = list(number)
  default     = [50, 80, 100]
}

variable "alert_email" {
  description = "Email que recibe los avisos del presupuesto."
  type        = string

  validation {
    condition     = can(regex("^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$", var.alert_email))
    error_message = "alert_email debe ser una dirección de correo válida."
  }
}
