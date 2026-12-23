# Multi-AZ highly available Amazon EKS reference implementation

A Terraform reference for one EKS cluster across three Availability Zones in one AWS Region. This is a production-oriented starting point, not a zero-cost sandbox. Review capacity, security, quotas and cost before applying.

## Included design

- AWS-managed EKS control plane, which is itself distributed across three AZs.
- Three public /24, three private worker /19 and three isolated control-plane /28 subnets.
- NAT Gateway per AZ; VPC Flow Logs; private worker nodes; private-only EKS API endpoint.
- One on-demand managed node group baseline in each AZ, reserved for Karpenter and platform services.
- Karpenter controller with Pod Identity, interruption queue and an on-demand EC2 NodePool using several instance families.
- KMS-backed Kubernetes Secret encryption and EKS API/audit/authenticator/controller-manager/scheduler logs.
- A six-replica app example with zone/host spread, PDB, HPA and startup/readiness/liveness probes.

Baseline versions: Region ap-south-1, EKS Kubernetes 1.37, EKS module 21.29.0, VPC module 6.9.0, AWS provider 6.75.x, Karpenter 1.15.3. Karpenter 1.15.x is the compatibility line for Kubernetes 1.37; re-check compatibility before upgrades.

## Network plan

The default VPC is 10.40.0.0/16. Each AZ has a public /24 for internet-facing load balancers and NAT, a private /19 for nodes and VPC-CNI Pod IPs, and a dedicated isolated /28 for EKS control-plane cross-account ENIs. Keeping worker churn out of the /28 control-plane subnets protects ENI headroom.

A /19 provides about 8K IPv4 addresses per AZ before AWS reservations. Monitor AvailableIpAddressCount, ENI/IP allocation, prefix delegation, warm IP targets and Pod density. If the VPC approaches its address budget, plan a secondary VPC CIDR and dedicated Pod subnets or evaluate IPv6.

## Prerequisites

1. AWS account and an IAM identity allowed to create VPC, NAT Gateway, EKS, EC2, IAM, KMS, CloudWatch, SQS, EventBridge and EKS access-entry resources.
2. Terraform >= 1.5.7, AWS CLI v2 and kubectl.
3. Three opt-in-not-required AZs in the selected Region.
4. A VPC-connected Terraform/admin runner. The EKS API endpoint is private-only.
5. For team use, a separate S3 state bucket with versioning, encryption, public-access blocking and restricted IAM permissions.

## Deploy

From this directory:

~~~bash
cp terraform.tfvars.example terraform.tfvars
# Edit name, Region, CIDR, versions, tags and cost-centre values.
aws sts get-caller-identity
terraform init
terraform fmt -check -recursive
terraform validate
terraform plan -out=tfplan
terraform apply tfplan
~~~

For shared/team use, configure an S3 backend bucket before the first init. The backend.s3.hcl.example file is a partial backend configuration; because Terraform cannot switch backends by variable, add this block inside the terraform block in versions.tf:

~~~hcl
backend "s3" {}
~~~

Then copy and edit the example backend file and initialize:

~~~bash
cp backend.s3.hcl.example backend.s3.hcl
terraform init -backend-config=backend.s3.hcl
~~~

For a disposable local learning environment, omit the backend block and use local state. Do not use local state for a shared production deployment.

## Configure access and apply Karpenter capacity

Run from a host that can reach the private endpoint:

~~~bash
aws eks update-kubeconfig --name <cluster-name> --region <region>
kubectl get nodes -o wide
kubectl get pods -A

export CLUSTER_NAME=reliable-eks
envsubst < kubernetes/karpenter-nodeclass.yaml.tpl | kubectl apply -f -
kubectl apply -f kubernetes/karpenter-nodepool.yaml
kubectl get ec2nodeclass,nodepool
~~~

The Terraform execution identity receives temporary bootstrap administrator access through the cluster-creator access entry. Replace this with explicit least-privilege EKS access entries for named admin and deployment roles before team handover.

The EC2NodeClass discovers private subnets and the Karpenter-tagged node security group. The NodePool defaults to on-demand instances. Add Spot only as a separate pool for interruption-tolerant workloads.

## Validate workload distribution

Replace the sample image with an immutable digest from your own registry:

~~~bash
kubectl apply -f kubernetes/ha-sample-app.yaml
kubectl -n reliability-demo get pods -o wide
kubectl -n reliability-demo get pdb,hpa
kubectl get nodes -L topology.kubernetes.io/zone
~~~

Six replicas with soft zone/hostname spreading and PDB minAvailable=4 leave room for one-AZ loss when replicas are evenly distributed. PDBs constrain voluntary evictions; they do not prevent involuntary node/AZ loss. Verify placements and spare capacity in the two surviving zones.

## Production controls still required

- Install AWS Load Balancer Controller or Gateway API controller with Pod Identity/IRSA; this stack only tags public subnets and does not create an application ALB.
- Install EBS CSI with its own Pod Identity role when EBS is required. EBS is AZ-scoped; use Multi-AZ managed data services for cross-zone state.
- Add a network policy engine and default-deny namespace policies where required.
- Use Secrets Manager/External Secrets or Secrets Store CSI for secret rotation; at-rest encryption is not rotation.
- Export metrics/logs/traces and monitor node readiness, unschedulable Pods, Pod IP headroom, CoreDNS, CNI, NAT, API errors, PDB-blocked drains and SLO burn.
- Configure application-consistent backups and test restores. Multi-AZ is not Regional DR; define RPO/RTO and a separate Region recovery plan.
- Upgrade one Kubernetes minor at a time; validate add-ons, node AMIs and controllers. Use surge capacity, canaries and PDB-aware drains.
- Ensure EC2 quotas, instance capacity, subnet IPs, load-balancer targets and database connections can absorb a full AZ loss.
- Three NAT gateways, baseline EC2 nodes, control-plane hours, logs, KMS and inter-AZ traffic all cost money.

## Failure-test checklist

| Test | Expected result |
|---|---|
| Drain one worker node | PDB and spread keep the service above its minimum; replacement joins |
| Simulate one AZ impairment in non-production | Two AZs continue serving; Karpenter launches capacity in healthy AZs |
| Stop Karpenter controllers | Current workloads continue; AZ-local managed node groups keep bootstrap capacity |
| Exhaust Pod IPs in a test subnet | Alerts fire before Pod creation fails; other AZ capacity remains |
| Break CoreDNS in a test namespace | DNS SLO/alerts identify the dependency and recovery runbook works |
| Block one AZ's NAT in a test | Other AZs retain independent egress |
| Upgrade EKS and nodes in staging | Add-ons and workloads stay healthy; rollback/upgrade runbook is proven |
| Restore application data | Actual consistency, RPO and RTO are measured |

## Cleanup

Deletion protection is enabled. For a disposable environment, first set deletion_protection=false in the EKS module and apply that change, then run terraform destroy. Remove NodePool/EC2NodeClass and check for retained volumes or external data. Do not use destroy as a production rollback.

## Official references

- [EKS reliability](https://docs.aws.amazon.com/eks/latest/best-practices/reliability.html)
- [EKS subnet planning](https://docs.aws.amazon.com/eks/latest/best-practices/subnets.html)
- [EKS data-plane guidance](https://docs.aws.amazon.com/eks/latest/best-practices/data-plane.html)
- [EKS application availability](https://docs.aws.amazon.com/eks/latest/best-practices/application.html)
- [EKS Kubernetes version lifecycle](https://docs.aws.amazon.com/eks/latest/userguide/kubernetes-versions.html)
- [Karpenter compatibility](https://karpenter.sh/docs/upgrading/compatibility/)
- [Karpenter NodePools](https://karpenter.sh/docs/concepts/nodepools/)
- [Karpenter EC2NodeClasses](https://karpenter.sh/docs/concepts/nodeclasses/)
- [Terraform EKS module 21.29.0](https://registry.terraform.io/modules/terraform-aws-modules/eks/aws/21.29.0)
- [Terraform VPC module 6.9.0](https://registry.terraform.io/modules/terraform-aws-modules/vpc/aws/6.9.0)
