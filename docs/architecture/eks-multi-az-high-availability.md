# Multi-AZ highly available Amazon EKS cluster

## Architecture

![Three-AZ EKS production architecture](../assets/architecture/eks-multi-az-ha.svg)

This reference deploys one EKS cluster in one AWS Region across three AZs. The EKS control plane is AWS-managed and designed to run across three AZs. Customer-owned reliability work includes the VPC, worker/data plane, application replica placement, dependencies, capacity and operational recovery. See [AWS EKS reliability guidance](https://docs.aws.amazon.com/eks/latest/best-practices/reliability.html).

## Chosen topology

| Layer | Design | Reliability intent |
|---|---|---|
| EKS control plane | EKS-managed, three-AZ service | AWS owns API server and etcd control-plane availability |
| Cluster subnets | Three isolated /28 subnets | Protect control-plane ENI headroom from node/Pod churn |
| Worker networking | Three private /19 subnets | Large per-AZ Pod and node address pool |
| Public edge | Three public /24 subnets | ALB/NLB ingress and per-AZ NAT gateways |
| Egress | One NAT gateway per AZ | Avoid a single NAT dependency across zones |
| Bootstrap compute | One on-demand managed node group per AZ | Keep Karpenter and critical platform pods running during provisioning incidents |
| Elastic compute | Karpenter NodePool, multiple instance families | Replace failed nodes and scale pending workloads in healthy AZs |
| Authentication | EKS API access entries and Pod Identity | No static cluster or workload AWS keys |
| Encryption | KMS-backed Kubernetes Secret encryption | Encrypt sensitive API objects at rest |
| Telemetry | EKS control-plane logs, VPC Flow Logs and workload telemetry | Diagnose API, network, scheduling and application failures |

## Failure-domain reasoning

**Control plane:** AWS runs the EKS control plane across three AZs. This does not automatically make customer workloads highly available; Pods still need redundant worker capacity, replica spreading and resilient dependencies. See [AWS reliability best practices](https://docs.aws.amazon.com/eks/latest/best-practices/reliability.html).

**Worker nodes:** A baseline managed node group in each AZ hosts Karpenter controllers and platform services. Karpenter provisions workload nodes into all eligible private subnets. AWS recommends spreading worker nodes and Pods across AZs and using topology spread constraints. See [EKS data-plane guidance](https://docs.aws.amazon.com/eks/latest/best-practices/data-plane.html).

**Application replicas:** For a one-AZ-loss design, calculate surviving replicas and required throughput. The example uses six replicas and soft spread across zones and hosts. ScheduleAnyway avoids making a rollout permanently unschedulable if one AZ is unavailable; capacity policies and alerts must still reveal skew.

**Disruption budgets:** PDBs limit voluntary eviction during drains; they do not prevent involuntary loss of a node or AZ. Set a PDB from the application's minimum healthy capacity and leave spare capacity for surviving zones.

**Networking:** The VPC CNI allocates Pod IPs from subnet address space. Model per-AZ addresses, ENIs, max Pods, prefix delegation and warm IP targets. Keep control-plane ENI subnets separate. See [EKS subnet guidance](https://docs.aws.amazon.com/eks/latest/best-practices/subnets.html).

**Data:** EBS volumes are AZ-scoped; design stateful failover with Multi-AZ data services, replication, backups and restore testing. See [EKS data-plane guidance](https://docs.aws.amazon.com/eks/latest/best-practices/data-plane.html).

## Deployment source

The complete [Terraform and Kubernetes reference implementation](https://github.com/NirupamDebnath/sre-handbook/tree/main/examples/eks-multi-az) includes version pinning, VPC layout, EKS managed node groups, Karpenter IAM/Pod Identity/Helm deployment, NodeClass/NodePool manifests, an HA workload template and an operations README.

## Important limits

- Single-Region multi-AZ, not Regional disaster recovery.
- Does not deploy an application, RDS database, ALB controller, EBS CSI driver, network policy engine or cross-Region backup system.
- EKS API endpoint is private-only; provision and manage it from a network-connected runner.
- Three NAT gateways and baseline EC2 nodes increase cost.
- Karpenter's on-demand pool is the safe default. Add Spot only for interruption-tolerant workloads.

## Operational acceptance checks

1. Confirm all three AZs have a ready controller node and workload nodes can launch in all three.
2. Confirm Pods are distributed across AZs and nodes after rescheduling, rollout and scale-out.
3. Drain a node and prove the service remains above minimum healthy capacity.
4. In non-production, simulate one AZ loss and verify request success, p95/p99 latency, queue age and database headroom.
5. Confirm API access, CoreDNS, VPC CNI, Karpenter, NAT and Pod IP alerts work.
6. Restore application and data from backup; measure actual RPO and RTO.
7. Test Kubernetes upgrades, add-on compatibility and node replacement.
