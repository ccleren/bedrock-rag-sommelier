output "app_runtime_role_arn" {
  description = "Rol que asume el backend (perfil envero-app)."
  value       = aws_iam_role.app_runtime.arn
}

output "trusted_principal_arns" {
  description = "Principales que pueden asumir el rol (fíjalos en CI para que el plan no cambie)."
  value       = local.trusted_principals
}

output "generation_model_arn" {
  description = "ARN del inference profile que usa RetrieveAndGenerate."
  value       = local.inference_profile_arn
}
