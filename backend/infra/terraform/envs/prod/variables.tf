variable "aws_region" {
  type    = string
  default = "ap-south-1"
}
variable "name_prefix" {
  type    = string
  default = "suraksha-net"
}
variable "retention_days" {
  type = number
  validation {
    condition     = var.retention_days >= 30
    error_message = "Production evidence retention must be explicit and at least 30 days."
  }
}
variable "internal_api_base_url" {
  type = string
}
