# Production EKS reference architecture

This is a reference pattern, not a universal blueprint. Confirm scale, security, compliance, latency, data residency, workload type and cost before choosing boundaries.

## Logical architecture

```mermaid
flowchart TB
  U[Customers / mobile / web] --> DNS[Route 53]
  DNS --> EDGE[CloudFront / AWS WAF]
  EDGE --> ALB[Application Load Balancer]
  subgraph VPC[Application VPC across 3 Availability Zones]
    subgraph A[AZ-a]
      N1[Private nodes / Karpenter]
      P1[Pods]
      N1 --> P1
    end
    subgraph B[AZ-b]
      N2[Private nodes / Karpenter]
      P2[Pods]
      N2 --> P2
    end
    subgraph C[AZ-c]
      N3[Private nodes / Karpenter]
      P3[Pods]
      N3 --> P3
    end
    ALB --> ING[Ingress / Gateway]
    ING --> SVC[Kubernetes Service]
    SVC --> P1
    SVC --> P2
    SVC --> P3
    P1 --> DB[(Managed database)]
    P2 --> CACHE[(Cache)]
    P3 --> QUEUE[(Queue / event bus)]
  end
  EKS[EKS managed control plane] -. manages .-> N1
  EKS -. manages .-> N2
  EKS -. manages .-> N3
  OBS[Metrics / logs / traces] --- P1
  OBS --- P2
  OBS --- P3
  IAM[IAM workload identity / Secrets Manager] --> P1
```

## Design dimensions

### Account, VPC and cluster boundaries

- Separate environments/trust boundaries using AWS accounts where isolation, blast radius, billing or compliance justify it.
- Shared clusters improve utilization and standardization but require namespace isolation, quotas, RBAC, network policy and admission controls.
- Cluster-per-team improves isolation/autonomy but increases control-plane, upgrade, add-on, observability and operations overhead.
- A common model is a small number of clusters aligned to environment, risk, region or platform boundary, with namespaces for application tenancy where acceptable.

### Networking

- Plan VPC and subnet address capacity. EKS VPC CNI assigns VPC addresses to Pods by default.
- Model node ENI/IP capacity, subnet fragmentation, warm IP targets, prefix delegation compatibility and non-pod consumers.
- Keep nodes private where possible. Design egress using NAT gateways, egress proxies or VPC endpoints.
- Spread private subnets and node capacity across AZs. Ensure load balancer subnets, target health and routing are correct.
- Treat DNS as a dependency: monitor CoreDNS capacity, autoscaling, upstream resolvers, cache and network paths.
- Security groups, NACLs, routes, NetworkPolicy and service-mesh policy operate at different layers.

### Compute and scaling

- Use managed node groups for predictable pools and Karpenter where flexible provisioning is useful.
- Set requests realistically; HPA uses resource/custom metrics while node provisioning reacts to unschedulable demand.
- Design for AZ loss using topology spread, anti-affinity, PDBs, spare capacity and dependency availability.
- PDB protects voluntary disruptions; it does not protect from sudden node/AZ failure and can block drains when constraints cannot be met.
- Set `minAvailable`/`maxUnavailable` considering replica count, rollout behavior and replacement capacity.

### Ingress and service exposure

- ALB offers HTTP/HTTPS Layer 7 routing and AWS integrations; NLB offers Layer 4 TCP/UDP and static IP/high-throughput options.
- Clarify TLS termination at CloudFront, ALB, gateway or application; define re-encryption and trust boundaries.
- Readiness controls endpoint eligibility. A Service may exist with no usable endpoints if selectors, readiness or EndpointSlice reconciliation are wrong.

### Identity, secrets and operations

- Prefer EKS Pod Identity or IRSA over static AWS keys; apply least-privilege IAM, short-lived credentials and KMS encryption.
- Protect Kubernetes API access with identity federation, RBAC, audit logging and break-glass controls.
- Standardize service metadata, golden signals, structured logs and trace context.
- Define add-on ownership, upgrades, version compatibility, node AMI lifecycle and rollback/contingency.
- Back up Kubernetes objects and persistent data; test restore in isolation and prove application consistency.

## Request path

```mermaid
sequenceDiagram
  participant C as Client
  participant R as Route53
  participant CF as CloudFront/WAF
  participant LB as ALB
  participant G as Ingress/Gateway
  participant S as Service
  participant P as Pod
  participant D as Data dependency
  C->>R: Resolve hostname
  R-->>C: DNS answer
  C->>CF: HTTPS request
  CF->>LB: Forward allowed request
  LB->>G: Healthy target
  G->>S: Route by host/path
  S->>P: Select ready endpoint
  P->>D: Database/cache/API call
  D-->>P: Response
  P-->>C: Application response
```

## Interview prompts

1. What changes if the application is stateful?
2. How do you survive one AZ loss without tripling normal capacity?
3. How do you prevent subnet IP exhaustion?
4. How do you upgrade nodes when PDBs block drains?
5. How do you isolate noisy tenants?
6. What belongs in a separate AWS account or cluster?
7. What fails if ALB controller, CoreDNS or CNI is unhealthy?

## Official references

- [Amazon EKS best practices](https://docs.aws.amazon.com/eks/latest/best-practices/introduction.html)
- [EKS networking](https://docs.aws.amazon.com/eks/latest/userguide/eks-networking.html)
- [VPC CNI](https://docs.aws.amazon.com/eks/latest/userguide/managing-vpc-cni.html)
- [Karpenter](https://karpenter.sh/docs/)
- [Pod disruptions](https://kubernetes.io/docs/concepts/workloads/pods/disruptions/)
- [Topology spread constraints](https://kubernetes.io/docs/concepts/scheduling-eviction/topology-spread-constraints/)
