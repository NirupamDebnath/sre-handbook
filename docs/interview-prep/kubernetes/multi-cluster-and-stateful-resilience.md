# Multi-cluster and stateful resilience

This chapter consolidates design discussions on cross-cluster service connectivity, StatefulSet identity, and backup/restore. Validate exact capabilities against the Kubernetes distribution, CNI, CSI driver, cloud provider, and database version.

## 1. Cross-cluster service connectivity

Cross-cluster communication composes network reachability, service discovery, traffic management, workload identity, security, observability, and lifecycle automation.

| Dimension | Design questions |
|---|---|
| Network | Same routable network or separate networks? Non-overlapping Pod/Service CIDRs? Valid forward and return routes? |
| Discovery | How are services exported/imported and resolved? How are stale endpoints removed? |
| Traffic | Locality, global balancing, failover, draining, retries, timeouts, circuit breakers? |
| Identity | Which workloads are trusted? How are certificates issued and rotated? |
| Resilience | What happens on cluster, gateway, region, or partition failure? |
| Observability | Can telemetry identify source/destination cluster and gateway? |
| Lifecycle | How are clusters onboarded, upgraded, and decommissioned? |

### Common topologies

**Single routable network:** direct Pod routing may be possible if the CNI and underlay route Pod addresses. CIDR planning, routing, return paths, MTU, and security controls remain essential.

**Multiple networks:** private connectivity joins the networks, while east-west gateways provide a controlled service-to-service path. A service mesh does not create the underlying network route by itself.

### Service discovery and routing

Options include Kubernetes Multi-Cluster Services (MCS) API implementations using ServiceExport/ServiceImport semantics, Istio multicluster discovery, DNS federation, or global load balancing. An MCS ServiceExport does not create cloud routes or firewall rules.

Decide explicitly whether to prefer local endpoints or balance globally; active-active or active-passive; what health signal triggers failover; how connections drain; what bounded retry/timeout budget prevents retry storms; and how failback is controlled.

Use workload identity rather than trusting source IP alone. Define trust domains, mTLS, authorization, certificate rotation, least-privilege network paths, trace propagation, and telemetry labels by cluster, region, namespace, service, and gateway.

Technology roles differ: VPC peering/Transit Gateway/VPN provide network connectivity; CNI/dataplane such as Cilium provides Pod networking and policy capabilities; MCS or Istio provides service discovery semantics; Istio can provide workload identity, mTLS, and traffic management; global DNS/load balancers provide global entry-point decisions.

Two healthy clusters do not guarantee application HA if both depend on one database, identity provider, DNS service, or other shared dependency.

## 2. StatefulSet stable identity

A StatefulSet provides stable ordinal identity (`db-0`, `db-1`, `db-2`). A recreated Pod reuses its logical name and ordinal, although its Pod UID and IP can change.

A governing Headless Service referenced by `spec.serviceName` provides stable per-Pod DNS names, for example `db-1.db-headless.production.svc.cluster.local`. `volumeClaimTemplates` creates a per-ordinal PVC such as `data-db-1`; the replacement Pod can reuse that claim subject to storage topology and attachment constraints.

StatefulSets do not implement database replication, consensus, leader election, transaction consistency, backups, or application-level failover. The database/application or an appropriate operator must provide clustering semantics. A Headless Service has no virtual ClusterIP and does not load-balance through a Service VIP. Endpoint DNS publication is normally readiness-sensitive; `publishNotReadyAddresses` changes this and should be intentional.

## 3. Backup and restore design

Start with explicit recovery objectives: **RPO** is maximum acceptable data loss; **RTO** is maximum acceptable service recovery time.

Separate Kubernetes resource recovery from application data recovery:

- **Kubernetes/platform:** StatefulSets, Services, ConfigMaps, policies, RBAC, CRDs, operators, and protected Secrets. Use GitOps/IaC as the declarative source of truth; tools such as Velero can back up resources and supported persistent data.
- **Application data:** prefer database-native, application-consistent backups. PostgreSQL base backup plus continuous WAL archiving enables PITR. CSI snapshots can accelerate recovery but are not automatically database-consistent and do not alone provide transaction-log PITR.

Protect copies outside the production cluster and preferably in a separate account/region. Encrypt in transit/at rest, use least privilege, protect KMS keys, apply immutability/retention where required, and audit access and deletion.

### Restore sequence

1. Provision/validate target infrastructure, cluster, networking, IAM, KMS, and storage.
2. Restore CRDs and operators in a compatible order.
3. Reconcile declarative resources from GitOps or restore the selected resource backup.
4. Provision target PVCs/volumes or restore supported snapshots.
5. Restore the base backup and replay transaction logs to the chosen recovery point.
6. Validate database consistency and business invariants.
7. Start dependent workloads, run smoke tests, then shift traffic.
8. Record achieved RPO/RTO and recovery evidence.

Prevent two independent writable primaries. Define promotion, fencing, and failback to avoid split-brain. Cross-region volume replication alone does not provide database consistency or safe application failover.

Measure backup success and age, WAL/archive lag, restore duration, validation results, storage growth, and achieved RPO/RTO. Run isolated restore drills regularly and full regional recovery exercises periodically. A job marked Completed is not proof of recoverability.

## 4. Principal-level design checklist

- [ ] Network CIDRs, routes, MTU, firewalls, and return paths are documented.
- [ ] Service discovery and endpoint lifecycle are tested.
- [ ] Locality, failover, timeout, retry, and circuit-breaker behavior are explicit.
- [ ] Workload identity, trust, mTLS, authorization, and certificate rotation are operational.
- [ ] Stateful replication and split-brain prevention are defined.
- [ ] RPO/RTO are agreed with service owners.
- [ ] Backups are isolated, encrypted, retained, and restorable.
- [ ] Restore drills validate data integrity and business workflows.
- [ ] Telemetry distinguishes clusters, regions, and gateways.
- [ ] Cluster onboarding, upgrades, and decommissioning are automated.

## 5. Interview prompts

1. Design service connectivity between EKS clusters in separate VPCs.
2. Trace a request through DNS, an east-west gateway, mTLS, endpoint selection, and the return path.
3. What does StatefulSet guarantee when a Pod is recreated, and what remains the database's responsibility?
4. Design backup/restore for a database StatefulSet with a five-minute RPO and one-hour RTO.
5. How do you prevent split-brain during regional failover?
6. How would you prove a backup is usable rather than merely successfully created?