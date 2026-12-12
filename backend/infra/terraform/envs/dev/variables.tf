variable "aws_region" {
  type    = string
  default = "ap-south-1"
}
variable "name_prefix" {
  type    = string
  default = "suraksha-net"
}
variable "retention_days" {
  type    = number
  default = 0
}
variable "internal_api_base_url" {
  type    = string
  default = "https://api.example.invalid"
}
