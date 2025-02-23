# resource "aws_cognito_identity_provider" "oidc" {
#   count = var.enable_oidc ? 1 : 0
#
#   provider_name = var.oidc_provider_name
#   user_pool_id  = module.cognito_user_pool.id
#   provider_type = "OIDC"
#
#   provider_details = {
#     client_id       = var.oidc_client_id
#     client_secret   = var.oidc_client_secret
#     issuer          = var.oidc_issuer_url
#     authorize_scopes = "openid email profile"
#   }
#
#   attribute_mapping = {
#     email            = "email"
#     email_verified   = "email_verified"
#     profile          = "profile"
#     custom:chatbot_role = "custom:chatbot_role"
#   }
# }
#
# variable "enable_oidc" {
#   type    = bool
#   default = false
# }
#
# variable "oidc_provider_name" {
#   type    = string
#   default = ""
# }
#
# variable "oidc_client_id" {
#   type    = string
#   default = ""
# }
#
# variable "oidc_client_secret" {
#   type    = string
#   default = ""
# }
#
# variable "oidc_issuer_url" {
#   type    = string
#   default = ""
# }
