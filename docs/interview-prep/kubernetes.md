# Kubernetes interview preparation

A focused Kubernetes preparation track for senior SRE, platform engineering, and technical leadership interviews.

The material covers cluster internals, workload lifecycle, scheduling, networking, storage, security, production troubleshooting, command-line diagnostics, rollout safety, and Principal Engineer interview drills.

## Chapters

- [Architecture and API machinery](kubernetes/architecture.md)
- [Workloads and scheduling](kubernetes/workloads-and-scheduling.md)
- [Networking](kubernetes/networking.md)
- [Storage](kubernetes/storage.md)
- [Security](kubernetes/security.md)
- [Production troubleshooting](kubernetes/troubleshooting.md)
- [CLI reference and rollout troubleshooting](kubernetes/cli-and-rollout-scenarios.md)
- [Multi-cluster and stateful resilience](kubernetes/multi-cluster-and-stateful-resilience.md)
- [Interview drills and platform design](kubernetes/interview-drills.md)

Start with architecture, then progress through workloads, networking, storage, and security. Use troubleshooting, the CLI reference, the multi-cluster/stateful resilience chapter, and interview drills to practise explaining mechanisms, evidence, mitigation, trade-offs, and prevention.

The general Kubernetes operations material remains under [Cloud and Kubernetes](../kubernetes/index.md) in the handbook.


# Secure multi-tenant Kubernetes hosting platform on AWS

## 1. Design goals and assumptions

Design an internal developer platform that lets multiple application teams deploy and operate workloads on Amazon EKS with self-service workflows and consistent guardrails. The platform must balance tenant isolation, availability, utilization, developer autonomy, compliance, and operational complexity.

Start with workload classification rather than assuming one cluster topology fits every team. Record each workload's data classification, regulatory boundary, trust level, availability tier, network exposure, resource profile, statefulness, operational ownership, and recovery objectives.

Platform principles:

- Secure-by-default paved roads, with documented exception paths.
- Separate administrative/control-plane privileges from application-team privileges.
- Treat accounts, clusters, namespaces, nodes, and workloads as distinct isolation layers.
- Automate provisioning, policy, upgrades, and recovery; make drift visible.
- Prefer immutable, provenance-verified artifacts and declarative delivery.
- Design failure domains and recovery before selecting cluster count.

## 2. Account, VPC, and cluster boundaries

Use AWS Organizations with organizational units and service control policies (SCPs) to establish account-level guardrails. A common structure is:

- **Security/log archive account:** organization-wide CloudTrail, security findings, audit retention, central log archive.
- **Network/shared-services account:** controlled Transit Gateway, DNS resolver endpoints, egress inspection, shared connectivity, and approved platform services.
- **Platform/cluster accounts:** EKS clusters, cluster networking, node roles, cluster add-ons, and platform operations.
- **Application accounts:** dedicated accounts for workloads with stronger isolation, regulatory, data ownership, or chargeback requirements.

Keep production and non-production separated at least by account or a rigorously governed boundary. Separate accounts reduce IAM and resource blast radius and simplify billing and policy boundaries. They add account vending, cross-account role, networking, and operational complexity.

### Single versus multiple clusters

Do not choose cluster-per-team or one shared cluster universally.

| Model | Advantages | Costs and risks | Appropriate when |
|---|---|---|---|
| Shared cluster, namespace per team | High utilization, fewer control planes, simpler fleet operations | Shared API/control-plane and node failure domains; namespace is not a hard security boundary; noisy-neighbor and policy risks | Teams have similar trust, compliance, and availability requirements |
| Cluster per team | Stronger cluster-level isolation and independent upgrades/policies | More clusters, duplicated add-ons, lower utilization, higher upgrade and support burden | Team needs independent admin boundary, incompatible add-ons, high blast-radius isolation |
| Cluster per environment / product domain | Balance between utilization and isolation | Requires explicit tenant placement and lifecycle governance | Default pattern for many organizations |
| Dedicated account + cluster | Strong account/IAM/network and billing boundary | Highest operational and cost overhead | Regulated, sensitive, high-risk, or independently operated workloads |

**Recommended placement model:** shared multi-tenant clusters for standard workloads, dedicated clusters for high-trust-boundary or high-criticality workloads, and dedicated accounts/VPCs when account-level controls, data residency, or blast-radius reduction require them. A namespace alone must not be represented as equivalent to a separate AWS account or cluster.

Cluster boundaries should follow trust and failure domains, not merely org charts. Consider the number of clusters the platform team can patch, upgrade, observe, secure, and recover reliably.

## 3. EKS control plane and compute

EKS provides a managed Kubernetes control plane distributed across AWS Availability Zones. The platform team still owns API access, add-ons, worker capacity, networking, policy, upgrades, and workload operations.

### Node groups and Karpenter

Use managed node groups for stable, predictable pools where operational simplicity and controlled instance types are valuable: critical system workloads, platform agents, and baseline capacity.

Use Karpenter for dynamic application capacity when diverse instance types, rapid provisioning, consolidation, and workload-aware placement improve utilization. Define NodePools/EC2NodeClasses with constraints for architecture, instance family, capacity type, zones, subnet/security group selection, taints, limits, and disruption budgets.

A practical hybrid:

- Reserved/on-demand baseline capacity for CoreDNS, CNI, ingress, observability, and critical platform components.
- Karpenter-managed pools for bursty or variable application workloads.
- Dedicated pools for GPU, memory-heavy, latency-sensitive, or regulated workloads where required.
- Spot only for interruption-tolerant workloads with graceful shutdown and sufficient on-demand fallback.

Do not let autoscaling become an unbounded cost or capacity control. Set NodePool limits, namespace quotas, workload requests, disruption budgets, and organization-level budgets. Ensure system workloads cannot be starved by tenant workloads.

### Scheduling and isolation

Use requests/limits, PriorityClasses, taints/tolerations, affinity, topology spread, and PodDisruptionBudgets deliberately. Reserve capacity for platform components. Hard anti-affinity and strict topology spread improve separation but can make Pods Pending when capacity is constrained; choose hard versus soft constraints according to availability requirements.

## 4. VPC CNI, IP planning, DNS, ingress, and egress

### VPC and subnet design

Plan VPC, subnet, Pod, Service, and on-premises CIDRs before cluster creation. Avoid overlap across VPCs, peered networks, Transit Gateway attachments, VPNs, and connected clouds. Allocate private subnets across at least three AZs where available, with room for node ENIs, Pod IPs, load balancers, and growth.

With the Amazon VPC CNI, Pods commonly receive VPC-routable addresses from ENIs. This simplifies native VPC connectivity but makes subnet IP capacity a first-class scaling constraint. Monitor free IPs and ENI/prefix capacity; consider VPC CNI prefix delegation where supported and appropriate. Use dedicated Pod subnets or custom networking when it improves address management or security segmentation. Validate instance-type limits and warm IP/prefix settings.

### DNS

Run resilient CoreDNS replicas across failure domains with resource requests, topology spread, disruption budgets, and autoscaling where justified. Monitor request volume, latency, error codes, CPU throttling, and upstream forwarding health. Evaluate NodeLocal DNSCache for high-query clusters or node-local resilience. Restrict and monitor upstream DNS paths. Test internal and external resolution from multiple nodes.

### Ingress and north-south traffic

Use AWS Load Balancer Controller with ALB for HTTP/HTTPS ingress and NLB for suitable L4 use cases. Centralize TLS policy, certificate lifecycle, WAF where applicable, and public/private exposure rules. Prefer private ingress for internal services. Avoid giving every team unrestricted ability to create public load balancers; use approved Ingress/Gateway classes, policy, and account controls.

### Egress

Make outbound access intentional. Options include NAT gateways for controlled internet egress, centralized egress VPC with inspection/firewall, and VPC endpoints/PrivateLink for AWS services. Apply egress NetworkPolicy where supported and enforce higher-layer proxy/firewall controls for destinations and data exfiltration risk. Account for NAT gateway cost, port exhaustion, availability, and cross-AZ data charges.

### Cross-cluster and hybrid routing

Use Transit Gateway, VPC peering, VPN, or Direct Connect according to topology, scale, and latency. Validate non-overlapping CIDRs, forward and return routes, security groups, NACLs, DNS resolution, MTU, and route propagation. A service mesh does not create the underlying network path. For multi-cluster service communication, separately design service discovery (for example, an MCS implementation or mesh discovery), east-west gateways where networks are separate, workload identity, mTLS, locality, failover, and bounded retries.

## 5. Multi-tenant security model

Use defense in depth. Namespace tenancy is useful but is not a complete security boundary.

### Namespace and RBAC

Create namespaces through a platform onboarding workflow, not arbitrary self-service cluster-admin access. Apply team-scoped Roles/RoleBindings, service accounts, quotas, default-deny network policies, Pod Security Admission labels, and baseline policies at creation.

Application teams should generally manage namespaced application resources but not:

- ClusterRoles, ClusterRoleBindings, CRDs, admission webhooks, or cluster-wide controllers.
- Nodes, namespaces outside their ownership, CNI, CoreDNS, or ingress controller configuration.
- IAM roles for service accounts or cluster OIDC trust.
- Arbitrary privileged Pods, host networking, hostPath, hostPID, or hostIPC.

Use separate platform-admin, security-admin, and tenant roles. Integrate human access with IAM Identity Center/federated identity and short-lived access. Audit Kubernetes API actions and cloud IAM actions centrally.

### Workload identity

Use EKS Pod Identity or IAM Roles for Service Accounts (IRSA) to grant each workload a least-privilege IAM role. Avoid node instance roles as a shared credential source for application Pods. Scope trust to the intended cluster/namespace/service account and rotate credentials through supported mechanisms. Use separate identities for controllers and tenant workloads.

### Network policy

Apply default-deny ingress and egress policies in tenant namespaces, then explicitly allow required flows: DNS, ingress gateway, approved service dependencies, and telemetry endpoints. Confirm the chosen CNI and policy engine enforce the required Kubernetes NetworkPolicy semantics. Use security groups for Pods or other AWS network controls where they add value, understanding that they operate at a different layer from NetworkPolicy.

### Admission and workload policy

Use Pod Security Admission (baseline/restricted profiles as appropriate) and policy-as-code with Kyverno or Gatekeeper for organization-specific controls. Enforce approved registries, non-root execution, dropped capabilities, seccomp, read-only root filesystems where feasible, resource requests/limits, signed image requirements, and restrictions on privileged/host access. Provide exception workflows with owner, rationale, expiry, and compensating controls.

### Secrets

Prefer AWS Secrets Manager or Systems Manager Parameter Store with workload identity and the Secrets Store CSI Driver or External Secrets Operator, depending on operational requirements. Encrypt with KMS, scope access by workload, rotate credentials, and audit retrieval. Kubernetes Secrets are base64-encoded API objects, not inherently a complete secrets-management solution; enable encryption at rest and restrict API access. Never put secrets in Git, Helm values, image layers, or CI logs.

## 6. Secure software delivery and GitOps

Use Terraform for AWS accounts, VPCs, EKS, IAM, KMS, DNS, and shared infrastructure. Use Helm for packaged platform/application components and Kustomize for environment overlays or patching. Keep modules and chart versions pinned and reviewed.

A reference delivery flow:

1. Developer commits code and declarative deployment changes.
2. CI runs unit tests, static analysis, dependency and secret scanning.
3. Build a minimal image, generate SBOM, scan for vulnerabilities, and apply signing/provenance attestation.
4. Push immutable image digest to ECR; do not deploy mutable tags as the source of truth.
5. Policy checks validate manifests, resource settings, security context, and allowed registries.
6. GitOps controller (Argo CD or Flux) reconciles approved desired state into the target cluster.
7. Admission policy verifies signatures/attestations and runtime requirements.
8. Progressive delivery promotes based on health/SLO signals, with automated or operator-approved rollback.

Separate build and deploy identities. Use short-lived CI credentials through OIDC federation rather than long-lived cloud keys. Protect production branches, require reviews and checks, and record artifact digest, source revision, builder identity, and deployment event. Provenance should identify what was built, from which source, by which trusted workflow.

GitOps is the deployment control loop, not a substitute for secret management, admission policy, or runtime security. Restrict who can modify repositories and who can approve production promotion.

## 7. Observability, audit, SLOs, and platform health

Provide a shared observability platform with tenant-aware access controls and cost controls.

- **Metrics:** Prometheus-compatible collection and remote storage; cluster, namespace, workload, node, CNI, ingress, CoreDNS, autoscaler, and control-plane signals where available.
- **Logs:** centralized collection with tenant labels, retention tiers, redaction, and restricted access for sensitive namespaces.
- **Traces:** OpenTelemetry instrumentation/collectors with cross-service context propagation and tenant-aware access.
- **Audit:** EKS control-plane audit/authenticator logs, CloudTrail, admission decisions, IAM events, image/signature decisions, and GitOps changes.
- **Security:** runtime findings, vulnerability posture, policy violations, anomalous identity usage, and network flow evidence.

Define SLOs at both platform and tenant-service levels. Example platform indicators include API availability/latency, cluster provisioning lead time, workload scheduling latency, deployment success rate, DNS success/latency, ingress availability, node capacity, and policy/admission availability. Application teams own their service SLOs; the platform team owns the paved-road components and platform APIs.

Create golden dashboards and actionable alerts. Avoid high-cardinality labels and unrestricted tenant log access. Measure telemetry pipeline health and dropped data, not only application health.

## 8. Upgrades, node images, canaries, and rollback

Maintain a supported Kubernetes version policy and a fleet inventory. Track EKS version support, add-on compatibility, API deprecations, and Kubernetes version-skew rules. Upgrade in stages: non-production canary, representative production cluster, then fleet rollout.

A controlled sequence:

1. Review EKS release notes, deprecated APIs, add-on and CNI compatibility.
2. Scan manifests and cluster APIs for removed/deprecated resources.
3. Upgrade control plane within supported version-skew constraints.
4. Upgrade managed add-ons (VPC CNI, CoreDNS, kube-proxy or replacement dataplane, CSI drivers, observability agents) using tested compatibility matrices.
5. Roll nodes gradually using updated EKS-optimized AMIs or approved custom images.
6. Drain respecting PDBs, topology, capacity, and stateful storage constraints.
7. Validate DNS, networking, ingress, scheduling, autoscaling, admission, and workload SLOs.
8. Pause or roll back at defined health gates.

Use immutable node images, automated patch pipelines, and a canary node group/NodePool. Karpenter disruption budgets and consolidation settings must not undermine availability during upgrades. Rollback of control-plane versions is constrained; do not assume an EKS control plane can simply be downgraded. Prefer forward-fix plans and tested node/workload rollback paths.

## 9. Backup, restore, regional DR

Define RPO and RTO with service owners and classify workloads by recovery tier. Back up Kubernetes resources/configuration separately from application data. Keep IaC and GitOps as declarative sources of truth; protect cluster-specific state, CRDs, and required secrets appropriately.

For stateful systems, prefer database-native consistent backups and transaction-log/WAL archiving for PITR. CSI snapshots can accelerate recovery but do not automatically guarantee application consistency. Use Velero or equivalent for Kubernetes resources and supported volume data, validating plugin and CSI behavior.

Store backups outside the production cluster and preferably in a separate account and region. Encrypt with KMS, apply least privilege, retention/immutability controls, audit deletion, and test restore access. Regional DR must include network, IAM, KMS, DNS, registry/artifact access, dependencies, and traffic cutover—not only the EKS cluster.

Restore runbook:

1. Declare incident and select recovery point; prevent split-brain by fencing the old primary.
2. Provision target account/VPC/EKS and required platform add-ons.
3. Restore CRDs/operators and reconcile platform configuration.
4. Restore volumes or provision new storage.
5. Restore database base backup and replay logs to the selected point.
6. Validate data integrity and business invariants.
7. Start workloads in dependency order and validate service health.
8. Shift traffic, monitor, and document achieved RPO/RTO.
9. Define controlled failback after the original region is safe.

Run isolated restore drills regularly and full regional exercises periodically. A successful backup job is not evidence of recoverability.

## 10. Cost allocation, quotas, and capacity

Use AWS account and resource tags plus Kubernetes labels/annotations for team, product, environment, cost center, and service. Allocate shared costs (control planes, NAT, observability, shared gateways, idle capacity) using documented allocation rules. Use CUR/Cost Explorer or a cost platform and Kubernetes cost allocation for namespace/workload attribution.

Apply ResourceQuota and LimitRange per namespace; set default requests/limits and enforce requests for schedulable workloads. Use priority classes and quota scopes carefully so platform/system capacity is protected. Track CPU/memory requests versus usage, Pod density, IP consumption, ENI limits, storage growth, load balancer count, NAT data processing, and autoscaler headroom.

Capacity planning must include AZ loss, node upgrade/drain headroom, burst, DaemonSet overhead, Pod IP availability, and quotas. Autoscaling cannot create capacity when subnet IPs, service quotas, instance capacity, or regional limits are exhausted.

Provide cost feedback to teams rather than relying only on hard blocks. Use budgets and alerts, rightsizing recommendations, Spot for fault-tolerant workloads, and scheduled scale-down for non-production.

## 11. Developer self-service and onboarding

Expose a platform API, portal, or repository template that requests a service environment with approved defaults. A team onboarding flow should:

1. Register team, owners, support contacts, data classification, and cost center.
2. Select workload tier and cluster placement based on policy.
3. Create namespace/account/cluster resources through automation.
4. Bind team RBAC and workload IAM identity.
5. Apply quotas, network policies, Pod Security and admission policies.
6. Create GitOps application/project and approved deployment template.
7. Configure observability, dashboards, alerts, SLO metadata, and log access.
8. Provide DNS/ingress, secrets integration, and service catalog metadata.
9. Validate deployment and hand over runbooks and support expectations.

Offer paved-road templates for stateless services, workers, scheduled jobs, and approved stateful patterns. Teams should be able to deploy without waiting for manual platform tickets for routine operations, while exceptional permissions require explicit review.

## 12. Ownership, support, and governance

Define a clear responsibility model:

| Area | Platform team | Application team | Security/network teams |
|---|---|---|---|
| Accounts, VPCs, EKS lifecycle | Accountable/operator | Consulted | Guardrails and review |
| Cluster add-ons, CNI, ingress, DNS | Accountable/operator | Consumer | Security/network standards |
| Namespace app deployment | Paved road and guardrails | Accountable | Policy |
| Application code and runtime behavior | Enablement | Accountable | Consulted |
| Workload IAM and secrets usage | Templates/guardrails | Least-privilege consumer | IAM/security review |
| Service SLO and on-call | Platform SLO | Application SLO | Support as agreed |
| Backup/restore | Platform mechanisms and drills | Data consistency and app validation | Compliance controls |

Publish a service catalog, support hours, severity definitions, escalation path, ownership metadata, maintenance windows, incident communications, and deprecation policy. Maintain runbooks for cluster provisioning, access, DNS/network failures, node pressure, upgrade, certificate rotation, backup restore, and regional DR.

Use change governance proportionate to risk: peer review and automated tests for routine changes; staged rollout and explicit approval for high-risk network, IAM, admission, and cluster changes. Record exceptions with expiry and review. Measure platform adoption, deployment lead time, change failure rate, recovery time, ticket avoidance, SLO attainment, security posture, and cost per workload.

## 13. Trade-offs and decision framework

| Decision | Prefer option A when | Prefer option B when |
|---|---|---|
| Shared vs dedicated cluster | Similar trust, policy, compliance, and availability; utilization matters | Strong isolation, independent control, incompatible requirements, or blast-radius limits |
| Shared vs dedicated account | Common ownership and controls are sufficient | Regulatory/data boundary, billing ownership, or IAM blast-radius demands separation |
| Managed node groups vs Karpenter | Stable baseline, simpler operations, predictable pools | Dynamic heterogeneous workloads and efficient bin-packing matter |
| Direct Pod routing vs gateways | Routable non-overlapping networks and trusted connectivity | Separate networks, controlled cross-network boundary, or mesh gateway pattern |
| Namespace vs cluster isolation | Teams are within the same trust boundary and policies are enforceable | Namespace controls are insufficient for the threat/compliance model |
| Centralized vs per-cluster observability | Consistent operations and economies of scale | Data residency, tenant isolation, or regional autonomy requires separation |

Do not use namespace isolation as a substitute for account isolation where the threat model requires separate IAM and cloud-resource boundaries. Conversely, do not create a cluster per team without evidence that the isolation benefit justifies the additional fleet operations.

## 14. Principal Engineer interview summary

I would build a multi-account AWS foundation and a tiered EKS fleet. Standard teams would use shared clusters with namespace-level tenancy, strict RBAC, default-deny network policy, admission controls, workload identity, quotas, and secure GitOps delivery. Sensitive or high-criticality workloads would be placed in dedicated clusters and, where required, dedicated accounts and VPCs.

I would use managed node groups for stable platform capacity and Karpenter for elastic application capacity, with explicit subnet/IP planning because VPC CNI Pod addresses consume VPC capacity. Ingress and egress would be centrally governed, while cross-cluster connectivity would separately address routing, service discovery, workload identity, and failover.

The platform would provide Terraform-based infrastructure, Helm/Kustomize application packaging, image scanning and provenance verification, Argo CD reconciliation, and policy enforcement at admission. Metrics, logs, traces, audit, SLOs, and cost allocation would be built into onboarding rather than added later.

Finally, I would operate the platform as a product: documented service tiers, clear ownership, self-service onboarding, upgrade canaries, tested backup/restore and regional DR, published support boundaries, and measurable developer and reliability outcomes. The cluster topology would be a placement decision based on trust, regulation, blast radius, utilization, and operational capacity—not a universal rule.

## 15. Interview follow-up drills

1. A tenant attempts to deploy a privileged Pod and mount the host filesystem. Which controls block it, and at what layers?
2. A shared cluster experiences noisy-neighbor CPU and memory pressure. How do you contain impact and preserve platform capacity?
3. A cluster runs out of Pod IPs while EC2 capacity remains available. How do you diagnose and prevent recurrence?
4. A compromised application Pod attempts to access another team's service and AWS resources. Trace the identity, network, and admission controls.
5. How do you roll out a Kubernetes minor upgrade across 30 clusters without creating a fleet-wide outage?
6. Design a regional recovery exercise for a stateful service with explicit RPO/RTO and split-brain prevention.
7. How do you decide whether a team deserves a dedicated cluster or account?
8. How would you measure platform success beyond cluster uptime?

## 16. Architecture diagrams

The diagrams below show a reference implementation, not a mandatory topology. Cluster placement, account boundaries, and network paths must be adapted to the organization's trust model, compliance obligations, scale, and recovery objectives.

### 16.1 AWS organization and EKS fleet

The organization separates security and shared networking concerns from workload hosting. Standard workloads share clusters only when their trust and operational requirements are compatible; higher-risk workloads receive stronger boundaries.

```mermaid
flowchart TB
    ORG["AWS Organization"]
    ORG --> SEC["Security / Log Archive Account"]
    ORG --> NET["Network / Shared Services Account"]
    ORG --> NP["Non-Production Platform Account"]
    ORG --> PROD["Production Platform Account"]
    ORG --> ISO["Isolated Workload Account(s)"]

    SEC --> AUDIT["CloudTrail • Security Findings • Audit Archive"]
    NET --> TGW["Transit Gateway"]
    NET --> DNS["Route 53 Resolver / Shared DNS"]
    NET --> EGRESS["Controlled Egress / Inspection"]

    NP --> NPVPC["Non-Prod VPC"]
    NPVPC --> NPEKS["Shared Non-Prod EKS Fleet"]
    NPEKS --> NPN["Namespaces by Team"]

    PROD --> PVPC["Production VPC"]
    PVPC --> PEKS["Shared Production EKS Fleet"]
    PEKS --> PN["Namespaces by compatible trust tier"]

    ISO --> IVPC["Dedicated VPC"]
    IVPC --> IEKS["Dedicated EKS Cluster"]
    IEKS --> IWS["Sensitive / High-Criticality Workloads"]

    TGW -. approved connectivity .-> NPVPC
    TGW -. approved connectivity .-> PVPC
    TGW -. isolated routes .-> IVPC
    EGRESS -. governed outbound paths .-> NPVPC
    EGRESS -. governed outbound paths .-> PVPC
```

**Design notes**

- AWS accounts are the stronger boundary for IAM, billing, and account-level guardrails; clusters separate Kubernetes control planes and failure domains.
- Namespaces provide useful workload organization and policy scope, but do not replace account or cluster isolation where the threat model requires it.
- Transit Gateway connectivity is explicit and route-controlled. Do not assume every VPC or tenant should communicate with every other tenant.
- Security and audit collection should remain independent of the lifecycle of an individual workload cluster.

### 16.2 Tenant isolation inside a shared EKS cluster

A shared cluster is appropriate only for tenants that can safely share its control plane and underlying infrastructure failure domain. Enforce multiple independent controls rather than relying on namespaces alone.

```mermaid
flowchart TB
    IDP["Federated Workforce Identity"] --> RBAC["Team-scoped Kubernetes RBAC"]
    DEV["Developer / CI Identity"] --> GIT["Protected Git Repository"]
    GIT --> GITOPS["Argo CD / GitOps Controller"]
    GITOPS --> API["EKS API Server"]

    subgraph CLUSTER["Shared EKS Cluster — compatible trust tier"]
      API --> ADMISSION["Admission Policy<br/>Pod Security • Kyverno / Gatekeeper"]
      ADMISSION --> NSA["Team A Namespace"]
      ADMISSION --> NSB["Team B Namespace"]

      NSA --> A["Team A Pods"]
      NSB --> B["Team B Pods"]

      A --- AID["Team A Service Account"]
      B --- BID["Team B Service Account"]
      AID --> IRSA["EKS Pod Identity / IRSA"]
      BID --> IRSA

      NP["Default-deny NetworkPolicy"] -. scopes .-> NSA
      NP -. scopes .-> NSB
      QUOTA["ResourceQuota / LimitRange"] -. scopes .-> NSA
      QUOTA -. scopes .-> NSB
    end

    IRSA --> IAM["Least-privilege IAM Roles"]
    IAM --> AWS["Approved AWS APIs"]
    SEC["Secrets Manager + KMS"] --> CSI["Secrets Store CSI / External Secrets"]
    CSI --> A
    CSI --> B
    OBS["Metrics • Logs • Traces • Audit"] -. collects .-> A
    OBS -. collects .-> B
```

**Control mapping**

| Control | Primary purpose | Important limitation |
|---|---|---|
| RBAC | Restrict Kubernetes API actions | Does not restrict Pod-to-Pod traffic by itself |
| Admission / Pod Security | Reject unsafe workload specifications | Does not replace runtime controls |
| NetworkPolicy | Restrict Pod network communication | Requires an enforcing CNI/policy implementation |
| Pod Identity / IRSA | Scope AWS permissions to workload identity | IAM policy and trust conditions must still be least privilege |
| Quotas and limits | Bound tenant resource consumption | Do not guarantee capacity exists |
| Secrets integration | Centralize secret lifecycle and access | Application and platform access paths still need auditing |

### 16.3 North-south, east-west, and egress traffic

Ingress, in-cluster service traffic, cross-cluster communication, and outbound access are separate paths. A service mesh can provide identity and traffic policy, but it does not create missing VPC routes or firewall permissions.

```mermaid
flowchart LR
    USER["External Client"] --> WAF["WAF / Public Edge"]
    WAF --> ALB["ALB or NLB"]
    ALB --> GW["Ingress / Gateway"]
    GW --> SVC["Kubernetes Service"]
    SVC --> POD["Application Pod"]

    POD --> DNS["CoreDNS / NodeLocal DNS"]
    POD --> DEP["In-cluster Dependency"]

    POD --> EGRESS["Egress Gateway / Proxy"]
    EGRESS --> NAT["NAT or Central Egress VPC"]
    NAT --> EXT["Approved External API"]

    POD --> MESH["Mesh Identity + mTLS"]
    MESH --> EAST["East-West Gateway"]
    EAST --> ROUTE["TGW / VPC Peering / Private Connectivity"]
    ROUTE --> REMOTE["Remote Cluster Service"]

    POD --> AWSVPCE["VPC Endpoint / PrivateLink"]
    AWSVPCE --> AWSAPI["Approved AWS Service"]
```

**Troubleshooting sequence**

1. Confirm DNS resolution and the destination address.
2. Confirm the source and destination Pods, nodes, namespaces, and endpoint readiness.
3. Check NetworkPolicy, security groups, NACLs, and host firewall rules at their respective layers.
4. Validate forward and return routes, including Transit Gateway route tables and CIDR overlap.
5. Check ingress/gateway listeners, target health, service endpoints, and mesh authorization/mTLS.
6. Inspect NAT, proxy, VPC endpoint, and upstream service health for egress failures.
7. Use flow logs, packet captures, CNI observability, and application traces to identify the failing hop.

### 16.4 Secure GitOps delivery path

The build pipeline produces an immutable, verifiable artifact. GitOps reconciles approved desired state; admission policy provides a final enforcement point before workloads are accepted.

```mermaid
flowchart LR
    DEV["Developer Commit"] --> REVIEW["Pull Request / Review"]
    REVIEW --> CI["CI: Tests • SAST • Dependency / Secret Scan"]
    CI --> BUILD["Build Image"]
    BUILD --> SBOM["SBOM + Vulnerability Scan"]
    SBOM --> SIGN["Sign Image + Provenance"]
    SIGN --> ECR["Amazon ECR<br/>Immutable Digest"]
    REVIEW --> CONFIG["Deployment Config in Git"]
    CONFIG --> ARGO["Argo CD Reconciliation"]
    ECR --> VERIFY["Admission: Registry / Signature / Policy"]
    ARGO --> VERIFY
    VERIFY --> DEPLOY["Deploy to EKS"]
    DEPLOY --> HEALTH["Health + SLO Analysis"]
    HEALTH --> PROMOTE["Promote / Continue Rollout"]
    HEALTH --> STOP["Pause / Roll Back Workload"]
```

**Trust boundaries**

- CI may build and publish artifacts, but should not receive broad standing cluster-admin credentials.
- Production deployment changes require protected review and auditable promotion.
- Deploy by immutable image digest, not a mutable tag.
- Admission verifies artifact and workload policy at deployment time; pipeline checks alone are not sufficient.
- Rollback of an application release does not automatically reverse database schema or external side effects.

### 16.5 Regional disaster recovery sequence

Recover the platform and application data as separate but coordinated concerns. The recovery plan must include dependencies beyond Kubernetes, and the former primary must be fenced before promoting a replacement to avoid split-brain.

```mermaid
flowchart TB
    PRIMARY["Primary Region"] --> BACKUP["Cross-account / Cross-region Backups"]
    PRIMARY --> GIT["GitOps + IaC Source of Truth"]
    BACKUP --> DR["DR Region"]
    GIT --> DR
    DR --> INFRA["Provision VPC, IAM, KMS, EKS"]
    INFRA --> PLATFORM["Restore Add-ons, CRDs, Operators"]
    PLATFORM --> DATA["Restore Volumes / Database PITR"]
    DATA --> VALIDATE["Validate Integrity and Business Invariants"]
    VALIDATE --> WORKLOADS["Start Workloads in Dependency Order"]
    WORKLOADS --> TEST["Validate SLOs, DNS, Ingress, Dependencies"]
    TEST --> CUTOVER["Controlled DNS / Traffic Cutover"]

    INCIDENT["Declare DR Incident"] --> FENCE["Fence Old Primary / Prevent Split-Brain"]
    FENCE --> DR
    CUTOVER --> MONITOR["Monitor Recovery and Record Actual RPO / RTO"]
```

**Recovery gates**

- Confirm the selected recovery point and the business-approved RPO/RTO.
- Fence or otherwise prevent writes from the previous primary before promoting the recovery environment.
- Restore identity, KMS access, networking, DNS, registries, and external dependencies—not just Kubernetes objects.
- Validate database consistency and business invariants before routing production traffic.
- Record achieved recovery time and data loss, then run a controlled failback plan.

