data "aws_caller_identity" "current" {}
data "aws_region" "current" {}
data "aws_partition" "current" {}

# Convierte la identidad de quien ejecuta Terraform (p. ej. un rol asumido por
# SSO: arn:aws:sts::…:assumed-role/X/sesion) en el ARN del rol IAM, que es lo
# que admite una política de confianza.
data "aws_iam_session_context" "current" {
  arn = data.aws_caller_identity.current.arn
}

locals {
  partition  = data.aws_partition.current.partition
  region     = data.aws_region.current.region
  account_id = data.aws_caller_identity.current.account_id

  trusted_principals = length(var.trusted_principal_arns) > 0 ? var.trusted_principal_arns : [
    data.aws_iam_session_context.current.issuer_arn
  ]

  # El perfil de inferencia EU (p. ej. eu.amazon.nova-2-lite-v1:0) apunta al modelo
  # fundacional sin el prefijo geográfico (amazon.nova-2-lite-v1:0).
  foundation_model_id   = replace(var.inference_profile_id, "/^(eu|us|apac|global)\\./", "")
  inference_profile_arn = "arn:${local.partition}:bedrock:${local.region}:${local.account_id}:inference-profile/${var.inference_profile_id}"
}

data "aws_iam_policy_document" "trust" {
  statement {
    effect  = "Allow"
    actions = ["sts:AssumeRole"]
    principals {
      type        = "AWS"
      identifiers = local.trusted_principals
    }
  }
}

resource "aws_iam_role" "app_runtime" {
  name                 = "${var.name_prefix}-app-runtime"
  description          = "Rol que asume el backend local del sumiller (minimo privilegio)"
  assume_role_policy   = data.aws_iam_policy_document.trust.json
  max_session_duration = 3600
}

data "aws_iam_policy_document" "permissions" {
  # El backend busca con Retrieve y genera con Converse (InvokeModel): no necesita
  # RetrieveAndGenerate, que solo admite Resource "*".
  statement {
    sid       = "RetrieveFromKnowledgeBase"
    actions   = ["bedrock:Retrieve"]
    resources = [var.knowledge_base_arn]
  }

  # Bedrock consulta el perfil (GetInferenceProfile) antes de invocarlo.
  statement {
    sid       = "InvokeViaInferenceProfile"
    actions   = ["bedrock:InvokeModel", "bedrock:GetInferenceProfile"]
    resources = [local.inference_profile_arn]
  }

  # Un perfil cross-region (EU) enruta cada petición a una de varias regiones
  # europeas (hoy eu-central-1, eu-north-1, eu-south-1, eu-south-2, eu-west-1 y
  # eu-west-3), y Bedrock exige permiso sobre el modelo fundacional en la región
  # de destino. La lista
  # la gestiona AWS y puede cambiar, por eso la región va con comodín; la
  # condición limita el permiso a las invocaciones hechas A TRAVÉS de este perfil,
  # de modo que no sirve para llamar al modelo directamente en ninguna región.
  statement {
    sid       = "InvokeFoundationModelThroughProfileOnly"
    actions   = ["bedrock:InvokeModel"]
    resources = ["arn:${local.partition}:bedrock:*::foundation-model/${local.foundation_model_id}"]
    condition {
      test     = "StringEquals"
      variable = "bedrock:InferenceProfileArn"
      values   = [local.inference_profile_arn]
    }
  }
}

resource "aws_iam_role_policy" "app_runtime" {
  name   = "sommelier-runtime"
  role   = aws_iam_role.app_runtime.id
  policy = data.aws_iam_policy_document.permissions.json
}
