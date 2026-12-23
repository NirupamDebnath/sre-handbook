data "aws_availability_zones" "available" {
  state = "available"
  filter {
    name   = "opt-in-status"
    values = ["opt-in-not-required"]
  }
}
locals {
  cluster_name = var.cluster_name
  azs           = slice(data.aws_availability_zones.available.names, 0, 3)
  tags = merge({
    Project     = "reliable-eks"
    Environment = "production"
    ManagedBy   = "Terraform"
    Repository  = "sre-handbook"
  }, var.tags)
}

module "vpc" {
  source  = "terraform-aws-modules/vpc/aws"
  version = "6.9.0"
  name    = local.cluster_name
  cidr    = var.vpc_cidr
  azs     = local.azs

  # /19 private subnets provide address headroom for nodes and VPC-CNI Pods.
  private_subnets = [for i, _ in local.azs : cidrsubnet(var.vpc_cidr, 3, i)]
  public_subnets  = [for i, _ in local.azs : cidrsubnet(var.vpc_cidr, 8, 192 + i)]
  # Dedicated isolated /28s for EKS control-plane cross-account ENIs.
  intra_subnets   = [for i, _ in local.azs : cidrsubnet(var.vpc_cidr, 12, 3900 + i)]

  enable_nat_gateway      = true
  single_nat_gateway      = false
  one_nat_gateway_per_az  = true

  enable_flow_log                                  = true
  create_flow_log_cloudwatch_log_group             = true
  create_flow_log_cloudwatch_iam_role              = true
  flow_log_cloudwatch_log_group_retention_in_days  = 30

  public_subnet_tags = { "kubernetes.io/role/elb" = "1" }
  private_subnet_tags = {
    "kubernetes.io/role/internal-elb" = "1"
    "karpenter.sh/discovery"           = local.cluster_name
  }
  tags = local.tags
}

module "eks" {
  source  = "terraform-aws-modules/eks/aws"
  version = "21.29.0"

  name               = local.cluster_name
  kubernetes_version = var.kubernetes_version
  vpc_id             = module.vpc.vpc_id
  subnet_ids         = module.vpc.private_subnets
  control_plane_subnet_ids = module.vpc.intra_subnets

  # Private-only endpoint: deployment and admin hosts must be VPC-connected.
  endpoint_private_access = true
  endpoint_public_access  = false
  authentication_mode = "API"
  enable_cluster_creator_admin_permissions = true
  deletion_protection = true

  enabled_log_types = ["api", "audit", "authenticator", "controllerManager", "scheduler"]
  cloudwatch_log_group_retention_in_days = 90
  encryption_config = { resources = ["secrets"] }
  create_kms_key = true
  enable_kms_key_rotation = true
  kms_key_deletion_window_in_days = 30
  zonal_shift_config = { enabled = true }

  addons = {
    coredns = { most_recent = true }
    eks-pod-identity-agent = { before_compute = true, most_recent = true }
    kube-proxy = { most_recent = true }
    vpc-cni = { before_compute = true, most_recent = true }
  }

  # One on-demand bootstrap node group per AZ: Karpenter remains schedulable
  # even if one zone or the Karpenter workload capacity pool is impaired.
  eks_managed_node_groups = {
    for i, _ in local.azs : "karpenter-controller-${i + 1}" => {
      name           = "${local.cluster_name}-controller-${i + 1}"
      subnet_ids     = [module.vpc.private_subnets[i]]
      min_size       = 1
      desired_size   = 1
      max_size       = 2
      capacity_type  = "ON_DEMAND"
      ami_type       = "AL2023_x86_64_STANDARD"
      instance_types = ["m7i.large", "m6i.large", "m5.large"]
      disk_size      = 50
      labels = {
        "karpenter.sh/controller" = "true"
        "node-tier" = "platform"
      }
      node_repair_config = { enabled = true }
      update_config = { max_unavailable = 1 }
    }
  }

  node_security_group_tags = merge(local.tags, {
    "karpenter.sh/discovery" = local.cluster_name
  })
  tags = local.tags
}
