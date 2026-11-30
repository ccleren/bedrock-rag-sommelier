data "aws_partition" "current" {}

locals {
  oidc_host         = "token.actions.githubusercontent.com"
  repo              = "${var.github_owner}/${var.github_repo}"
  oidc_provider_arn = var.create_oidc_provider ? aws_iam_openid_connect_provider.github[0].arn : var.existing_oidc_provider_arn
  state_object_arn  = "arn:${data.aws_partition.current.partition}:s3:::${var.state_bucket_name}/${var.state_key}"
  state_bucket_arn  = "arn:${data.aws_partition.current.partition}:s3:::${var.state_bucket_name}"
}

# Solo puede haber un proveedor OIDC de GitHub por cuenta: si ya existe, pon
# create_oidc_provider = false y pasa su ARN en existing_oidc_provider_arn.
resource "aws_iam_openid_connect_provider" "github" {
  count          = var.create_oidc_provider ? 1 : 0
  url            = "https://${local.oidc_host}"
  client_id_list = ["sts.amazonaws.com"]
}

# ---------------------------------------------------------------------------
# Rol para kb-sync.yml: solo desde la rama main
# ---------------------------------------------------------------------------

data "aws_iam_policy_document" "kb_sync_trust" {
  statement {
    effect  = "Allow"
    actions = ["sts:AssumeRoleWithWebIdentity"]
    principals {
      type        = "Federated"
      identifiers = [local.oidc_provider_arn]
    }
    condition {
      test     = "StringEquals"
      variable = "${local.oidc_host}:aud"
      values   = ["sts.amazonaws.com"]
    }
    condition {
      test     = "StringEquals"
      variable = "${local.oidc_host}:sub"
      values   = ["repo:${local.repo}:ref:refs/heads/main"]
    }
  }
}

resource "aws_iam_role" "kb_sync" {
  name                 = "${var.name_prefix}-gha-kb-sync"
  description          = "GitHub Actions: sincroniza knowledge-base/ y lanza la ingesta"
  assume_role_policy   = data.aws_iam_policy_document.kb_sync_trust.json
  max_session_duration = 3600
}

data "aws_iam_policy_document" "kb_sync" {
  statement {
    sid       = "ListDocsBucket"
    actions   = ["s3:ListBucket"]
    resources = [var.docs_bucket_arn]
  }

  statement {
    sid       = "WriteDocs"
    actions   = ["s3:PutObject", "s3:DeleteObject"]
    resources = ["${var.docs_bucket_arn}/*"]
  }

  # Los ingestion jobs se autorizan sobre la KB (el data source no es un tipo de
  # recurso IAM propio en Bedrock).
  statement {
    sid = "IngestionJobs"
    actions = [
      "bedrock:StartIngestionJob",
      "bedrock:GetIngestionJob",
      "bedrock:ListIngestionJobs",
    ]
    resources = [var.knowledge_base_arn]
  }
}

resource "aws_iam_role_policy" "kb_sync" {
  name   = "kb-sync"
  role   = aws_iam_role.kb_sync.id
  policy = data.aws_iam_policy_document.kb_sync.json
}

# ---------------------------------------------------------------------------
# Rol para terraform-plan.yml: solo en pull requests, solo lectura
# ---------------------------------------------------------------------------

data "aws_iam_policy_document" "plan_trust" {
  statement {
    effect  = "Allow"
    actions = ["sts:AssumeRoleWithWebIdentity"]
    principals {
      type        = "Federated"
      identifiers = [local.oidc_provider_arn]
    }
    condition {
      test     = "StringEquals"
      variable = "${local.oidc_host}:aud"
      values   = ["sts.amazonaws.com"]
    }
    condition {
      test     = "StringEquals"
      variable = "${local.oidc_host}:sub"
      values   = ["repo:${local.repo}:pull_request"]
    }
  }
}

resource "aws_iam_role" "terraform_plan" {
  name                 = "${var.name_prefix}-gha-terraform-plan"
  description          = "GitHub Actions: terraform plan en pull requests (solo lectura)"
  assume_role_policy   = data.aws_iam_policy_document.plan_trust.json
  max_session_duration = 3600
}

resource "aws_iam_role_policy_attachment" "plan_readonly" {
  role       = aws_iam_role.terraform_plan.name
  policy_arn = "arn:${data.aws_partition.current.partition}:iam::aws:policy/ReadOnlyAccess"
}

# ReadOnlyAccess ya permite leer el estado; además, plan crea y borra el fichero
# de bloqueo (<key>.tflock) del bloqueo nativo de S3.
data "aws_iam_policy_document" "plan_state_lock" {
  statement {
    sid       = "ListStateBucket"
    actions   = ["s3:ListBucket"]
    resources = [local.state_bucket_arn]
  }

  statement {
    sid       = "ReadState"
    actions   = ["s3:GetObject"]
    resources = [local.state_object_arn]
  }

  statement {
    sid       = "StateLockFile"
    actions   = ["s3:GetObject", "s3:PutObject", "s3:DeleteObject"]
    resources = ["${local.state_object_arn}.tflock"]
  }
}

resource "aws_iam_role_policy" "plan_state_lock" {
  name   = "terraform-state-lock"
  role   = aws_iam_role.terraform_plan.id
  policy = data.aws_iam_policy_document.plan_state_lock.json
}
