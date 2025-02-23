variable "retain_on_delete" {
  type    = bool
  default = false
}

variable "enable_cognito_federation" {
  type    = bool
  default = false
}

variable "cognito_domain" {
  type    = string
  default = ""
}
