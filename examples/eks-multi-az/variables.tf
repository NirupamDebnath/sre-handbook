variable "cluster_name" {
  description = "Name of the EKS cluster."
  type        = string
  default     = "reliable-eks"
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{2,35}$", var.cluster_name))
    error_message = "Use 3-36 lowercase alphanumeric characters or hyphens, starting with a letter."
  }
}
variable "region" {
  description = "AWS Region; change to your approved workload Region."
  type        = string
  default     = "ap-south-1"
}
variable "kubernetes_version" {
  description = "EKS Kubernetes minor version. Confirm regional availability before applying."
  type        = string
  default     = "1.37"
}
variable "vpc_cidr" {
  description = "VPC CIDR; subnet tiers are carved from this range."
  type        = string
  default     = "10.40.0.0/16"
}
variable "karpenter_chart_version" {
  description = "Karpenter chart version compatible with the selected Kubernetes version."
  type        = string
  default     = "1.15.3"
}
variable "tags" {
  description = "Additional resource tags."
  type        = map(string)
  default     = {}
}
