output "vpc_id" {
  value = module.vpc.vpc_id
}

output "public_subnets" {
  value = module.vpc.public_subnets
}

output "private_subnets" {
  value = module.vpc.private_subnets
}

output "database_subnets" {
  value = module.vpc.database_subnets
}

output "nat_public_ips" {
  value       = module.vpc.nat_public_ips
}

output "private_route_table_ids" {
  value       = module.vpc.private_route_table_ids
}

# 공유 설정값 모음
output "config" {
  value = local.config
}
