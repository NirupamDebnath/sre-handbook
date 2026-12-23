data "aws_ecrpublic_authorization_token" "karpenter" {
  region = "us-east-1"
}

module "karpenter" {
  source  = "terraform-aws-modules/eks/aws//modules/karpenter"
  version = "21.29.0"
  cluster_name = module.eks.cluster_name
  create_pod_identity_association = true
  node_iam_role_name = "${local.cluster_name}-karpenter-node"
  node_iam_role_use_name_prefix = false
  node_iam_role_additional_policies = {
    AmazonSSMManagedInstanceCore = "arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore"
  }
  tags = local.tags
}

resource "helm_release" "karpenter" {
  name                = "karpenter"
  namespace           = "kube-system"
  create_namespace    = false
  repository          = "oci://public.ecr.aws/karpenter"
  repository_username = data.aws_ecrpublic_authorization_token.karpenter.user_name
  repository_password = data.aws_ecrpublic_authorization_token.karpenter.password
  chart               = "karpenter"
  version             = var.karpenter_chart_version
  wait                = false
  timeout             = 600

  values = [yamlencode({
    replicas = 3
    nodeSelector = {
      "karpenter.sh/controller" = "true"
      "kubernetes.io/os"         = "linux"
    }
    settings = {
      clusterName       = module.eks.cluster_name
      clusterEndpoint   = module.eks.cluster_endpoint
      interruptionQueue = module.karpenter.queue_name
      enableZonalShift  = true
    }
    controller = {
      resources = {
        requests = { cpu = "1", memory = "1Gi" }
        limits   = { memory = "1Gi" }
      }
    }
  })]
  depends_on = [module.eks, module.karpenter]
}
