output "cluster_name" { value = module.eks.cluster_name }
output "cluster_endpoint" {
  description = "Private Kubernetes API endpoint; requires VPC connectivity."
  value       = module.eks.cluster_endpoint
}
output "cluster_certificate_authority_data" { value = module.eks.cluster_certificate_authority_data }
output "vpc_id" { value = module.vpc.vpc_id }
output "availability_zones" { value = local.azs }
output "private_worker_subnet_ids" { value = module.vpc.private_subnets }
output "control_plane_subnet_ids" { value = module.vpc.intra_subnets }
output "karpenter_node_role_name" { value = module.karpenter.node_iam_role_name }
