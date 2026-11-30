output "kb_sync_role_arn" {
  description = "Rol para kb-sync.yml (variable AWS_KB_SYNC_ROLE_ARN del repo)."
  value       = aws_iam_role.kb_sync.arn
}

output "terraform_plan_role_arn" {
  description = "Rol para terraform-plan.yml (variable AWS_TF_PLAN_ROLE_ARN del repo)."
  value       = aws_iam_role.terraform_plan.arn
}

output "oidc_provider_arn" {
  value = local.oidc_provider_arn
}
