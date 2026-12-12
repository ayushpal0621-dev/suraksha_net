variable "environment" {
  type = string
  validation {
    condition     = contains(["dev", "prod"], var.environment)
    error_message = "Environment must be dev or prod."
  }
}

variable "name_prefix" {
  type    = string
  default = "suraksha-net"
}

variable "retention_days" {
  type    = number
  default = 0
  validation {
    condition     = var.retention_days == 0 || var.retention_days >= 1
    error_message = "Use zero to disable lifecycle expiry or a positive day count."
  }
}

variable "internal_api_base_url" {
  type = string
}
