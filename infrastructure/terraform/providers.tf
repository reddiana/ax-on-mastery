provider "aws" {
  region = var.region
  default_tags {
    tags = {
      "Managed_By" = "Terraform"
      "Purpose" = "AX-on-General-with-AWS"
    }
  }
}

provider "aws" {
  alias  = "bedrock-region"
  region = var.bedrock_region
}
