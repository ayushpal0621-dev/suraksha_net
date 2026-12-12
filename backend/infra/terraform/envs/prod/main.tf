terraform {
  required_version = ">= 1.6.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
    archive = {
      source  = "hashicorp/archive"
      version = "~> 2.4"
    }
  }
}

provider "aws" {
  region = var.aws_region
  default_tags {
    tags = {
      Application = "suraksha-net"
      Environment = "prod"
      ManagedBy   = "terraform"
    }
  }
}

module "core" {
  source         = "../../modules/core"
  environment    = "prod"
  name_prefix    = var.name_prefix
  retention_days = var.retention_days
  internal_api_base_url = var.internal_api_base_url
}
