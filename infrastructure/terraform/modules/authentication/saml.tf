# resource "aws_cognito_identity_provider" "saml" {
#   count = var.enable_saml ? 1 : 0
#
#   provider_name = var.saml_provider_name
#   user_pool_id  = module.cognito_user_pool.id
#   provider_type = "SAML"
#
#   provider_details = {
#     MetadataURL = var.saml_metadata_url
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
# variable "enable_saml" {
#   type    = bool
#   default = false
# }
#
# variable "saml_provider_name" {
#   type    = string
#   default = ""
# }
#
# variable "saml_metadata_url" {
#   type    = string
#   default = ""
# }
