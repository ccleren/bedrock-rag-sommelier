terraform {
  # >= 1.10 por el bloqueo nativo del estado en S3 (use_lockfile).
  required_version = ">= 1.10"

  required_providers {
    aws = {
      source = "hashicorp/aws"
      # 6.27.0 es la primera versión con S3 Vectors como vector store de Knowledge Bases.
      version = ">= 6.27.0, < 7.0.0"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.6"
    }
    time = {
      source  = "hashicorp/time"
      version = "~> 0.12"
    }
  }
}

provider "aws" {
  region = var.region

  default_tags {
    tags = {
      Project     = "bedrock-rag-sommelier"
      Environment = var.environment
      ManagedBy   = "terraform"
    }
  }
}
