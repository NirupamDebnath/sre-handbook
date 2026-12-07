# EKS production operations and incident scenarios

This chapter consolidates production-focused EKS topics from interview preparation: control-plane upgrades, blue-green cluster migration, CloudFront/ALB/NLB traffic switching, Pod IP exhaustion, CNI choices, NAT cost, VPC endpoints, and PostgreSQL degradation after an application release.

Treat the runbooks as decision frameworks. Verify current AWS service limits, feature availability, and version compatibility before applying them in production.

## 1. EKS control-plane upgrade

Amazon EKS operates the Kubernetes control plane, including the API server and etcd. The platform team does not manage or drain control-plane EC2 instances. The team remains responsible for compatibility, add-ons, worker nodes, API clients, workload validation, and recovery planning.

A control-plane upgrade is not the same as a blue-green worker-node replacement. EKS manages the control-plane transition; the customer prepares the cluster and validates the result.

### Pre-upgrade checklist

1. Review EKS Upgrade Insights, Kubernetes release notes, and EKS version-support timelines.
2. Identify deprecated and removed API versions in live resources, Helm charts, GitOps repositories, CRDs, and operators.
3. Check admission webhooks, controllers, CSI drivers, CNI, CoreDNS, kube-proxy, observability agents, and autoscaler compatibility.
4. Check Kubernetes version-skew requirements for managed, self-managed, and hybrid nodes and for clients/controllers.
5. Check cluster subnet availability, security groups, cluster IAM role, KMS permissions, and other EKS prerequisites. AWS documents available IP capacity requirements in cluster subnets during control-plane updates; verify the current requirement for the target configuration.
6. Capture baseline API availability, error rates, controller health, DNS, networking, and application SLOs.
7. Rehearse the same upgrade path in non-production.

Useful commands:

~~~bash
kubectl version
kubectl get nodes -o wide
kubectl get pods -A
kubectl get events -A --sort-by=.metadata.creationTimestamp
kubectl get --raw='/readyz?verbose'
~~~

### Upgrade sequence

- Upgrade one Kubernetes minor version at a time, following EKS-supported version transitions.
- Initiate the EKS control-plane update and monitor the update status until it completes.
- Validate API access, authentication, admission webhooks, CRDs, controllers, and audit/control-plane logs.
- Upgrade compatible EKS add-ons and platform controllers in a tested order.
- Upgrade worker nodes separately, using surge or blue-green node-group replacement.
- Validate DNS, CNI, ingress, storage, autoscaling, and application SLOs after each stage.

~~~bash
aws eks update-cluster-version \
  --name <cluster-name> \
  --kubernetes-version <target-version> \
  --region <region>

aws eks describe-update \
  --name <cluster-name> \
  --region <region> \
  --update-id <update-id>
~~~

### Rollback and recovery

Do not assume a Kubernetes control-plane downgrade is always available. EKS rollback capabilities and eligibility are version- and time-dependent; check current AWS documentation before relying on them. Prefer a tested forward-recovery plan. Workload rollback, node-group rollback, and control-plane version rollback are separate operations.

## 2. Worker-node upgrade and PDB-aware capacity

For managed node groups, prefer a launch-new-before-terminate update strategy for availability-sensitive workloads. Configure conservative update parallelism based on workload capacity. The node-group update setting limits node replacement concurrency; it does not directly guarantee application Pod availability.

A blue-green node-group approach is useful for major AMI, instance-family, or configuration changes:

1. Create the new node group with equivalent labels, taints, IAM, security groups, subnets, and storage/network requirements.
2. Ensure capacity exists in each required AZ.
3. Validate CNI, DNS, storage, ingress, and workload scheduling on the new nodes.
4. Cordon and drain old nodes gradually through the Eviction API.
5. Wait for replacement Pods to become Ready and verify SLOs before continuing.
6. Remove old capacity only after migration is complete.

### PDB and autoscaler incident

**Observed scenario:** a node upgrade was blocked because a PodDisruptionBudget would not allow further eviction while the autoscaler had reached its maximum node limit.

Separate two conditions:

- The PDB prevents voluntary eviction because the workload cannot tolerate another disruption.
- The replacement Pod cannot become Ready because the scheduler has nowhere to place it. Causes may include CPU/memory pressure, topology constraints, unavailable AZ capacity, subnet IP exhaustion, EC2 quota/capacity, or autoscaler limits.

~~~bash
kubectl get pdb -A
kubectl describe pdb <pdb-name> -n <namespace>
kubectl get pods -A -o wide
kubectl describe pod <pending-pod> -n <namespace>
kubectl get nodes
kubectl get events -A --sort-by=.metadata.creationTimestamp
~~~

**Mitigation:** verify the Pending Pod's scheduling reason and infrastructure constraints; temporarily increase approved autoscaler/node-group capacity after checking EC2 capacity, quotas, subnet IPs, and AZ placement; wait for the replacement Pod to become Ready; then continue draining one node at a time. Restore the approved capacity limit after the upgrade.

Do not routinely bypass PDB eviction with force deletion or disabling eviction. PDBs protect voluntary disruptions, not involuntary node failures, and direct deletion can bypass their protection.

## 3. In-place upgrade versus blue-green cluster migration

A new EKS cluster can be created at the target Kubernetes version, workloads redeployed from declarative configuration, and traffic progressively moved from the old cluster. This is a **platform migration**, not moving live Pods between clusters.

### Migration stages

1. Provision the new VPC/subnets, EKS cluster, IAM, KMS, node capacity, CNI, add-ons, and security controls through IaC.
2. Bootstrap platform controllers, GitOps, ingress, secrets, telemetry, policy, and autoscaling.
3. Deploy workloads from Git/Helm/Kustomize. Recreate Pods; do not assume Pod runtime state migrates.
4. Migrate or replicate stateful data using database-native replication/backup and a controlled cutover.
5. Validate service discovery, DNS, IAM, secrets, networking, storage, observability, and dependencies.
6. Shift traffic gradually and monitor error rate, latency, saturation, and business correctness.
7. Drain old connections and background work, retain the old environment for a defined rollback window, then retire it.

### Stateful migration risks

- Databases need replication, consistency checks, write fencing/cutover, and a recovery plan.
- EBS volumes are AZ-scoped; a StatefulSet manifest alone does not migrate volume data.
- Kafka consumers need offset/ownership coordination to avoid duplicate processing or missed messages.
- CronJobs and background workers must not execute twice unintentionally.
- Caches can often be rebuilt, but cache warm-up may cause a load spike.
- Session state should be externalised or deliberately migrated.

Blue-green offers stronger isolation and rollback by traffic redirection, but temporarily costs more and requires duplicate platform capacity and careful data/dependency coordination. In-place upgrades are usually simpler for routine single-minor upgrades when infrastructure architecture is not changing.

## 4. Traffic switching when CloudFront is in front of a load balancer

Keep the public edge stable where possible and switch traffic at the lowest layer that provides the required control.

### CloudFront → ALB → EKS

A common pattern is one stable CloudFront distribution and ALB, with weighted ALB target groups pointing to old and new cluster backends. This avoids changing CloudFront during the rollout.

Example progression: 100/0, 90/10, 50/50, 0/100 (old/new). Validate target registration, health checks, VPC reachability, security groups, and connection draining.

CloudFront caching matters: cache hits never reach the ALB, so ALB weights do not affect cached responses. Dynamic APIs commonly need a deliberate cache policy, often with caching disabled unless application semantics support it.

### CloudFront → NLB → EKS

An NLB operates at Layer 4. AWS added weighted target-group forwarding support for NLB listeners; verify listener/protocol/target compatibility and current feature constraints before relying on it.

NLB weights distribute **new connections**, not individual HTTP requests. Existing long-lived TCP/WebSocket connections are not instantly redistributed. A 10% connection weight does not guarantee 10% of users, requests, or revenue. Do not assume automatic failover to another weighted target group when one group becomes unhealthy; monitor health and implement an explicit traffic rollback policy.

CloudFront is an HTTP/HTTPS edge service, not a generic TCP proxy. Validate that the selected CloudFront origin type, protocol, ports, TLS behavior, and NLB configuration are supported. CloudFront origin groups provide primary/secondary failover, not general weighted canary routing. CloudFront continuous deployment with a staging distribution is a separate option for testing distribution/origin changes.

### Traffic migration checklist

- Keep the public hostname and certificate stable.
- Confirm both clusters are healthy and reachable.
- Validate session affinity and cross-version compatibility.
- Account for cache behavior and invalidation.
- Drain long-lived connections gracefully.
- Ensure database writes and background jobs have one clear owner.
- Define automated stop conditions and a tested rollback route.

## 5. Pod IP exhaustion and dedicated Pod subnets

### Problem context

The discussed production scenario involved Pod IP exhaustion because Pod networking competed for address capacity within an organizational subnet allocation. The team retained the control-plane networking allocation in the organisational subnet slice and created a separate, much larger subnet for Pod addressing, with approximately 64K available addresses.

The exact implementation details (for example, AWS VPC CNI custom networking/ENIConfig versus moving nodes to a different subnet) should be confirmed before describing them as the actual implementation.

### AWS VPC CNI custom networking model

With VPC-native Pod networking, Pods receive VPC addresses through ENIs. Custom networking can allocate Pod addresses from dedicated subnets while the node primary ENI remains in its node subnet. This keeps Pod IPs VPC-routable but requires planning for:

- Per-AZ Pod subnet capacity and route tables.
- ENI and instance-type limits.
- VPC CNI warm IP/prefix settings and allocation behavior.
- Security groups and ENIConfig mapping.
- Subnet free-address monitoring.
- Node density and scheduling limits.

A large subnet does not imply the same number of schedulable Pods; ENI/IP limits, node types, reserved addresses, and CNI configuration constrain capacity.

## 6. Cilium and Calico alternatives

Changing the CNI is an architectural decision, not an automatic NAT-cost optimisation.

| Design | Pod IP source | VPC-routable Pod IPs | Key trade-off |
|---|---|---|---|
| AWS VPC CNI custom networking | Dedicated VPC Pod subnets | Yes | Consumes VPC IPv4 addresses; native routing |
| Cilium AWS ENI IPAM | AWS ENIs and configured VPC subnets | Yes | eBPF datapath and ENI/IPAM operations |
| Cilium overlay / cluster-pool or multi-pool | Cilium-managed Pod CIDRs | Not by default | Encapsulation/routing and CIDR planning |
| Calico with AWS VPC CNI | AWS VPC CNI | Yes | Calico policy enforcement; does not itself remove VPC IP consumption |
| Calico CNI + Calico IPAM + VXLAN | Calico-managed Pod CIDRs | Not by default | Overlay overhead and external routing requirements |

### Cilium

- AWS ENI IPAM is the closest alternative when Pod IPs must remain VPC-routable and come from dedicated VPC subnets.
- Overlay modes can use independent Pod CIDRs and avoid consuming one VPC IPv4 address per Pod, but require overlay routing/encapsulation.
- Cilium provides eBPF-based networking, policy, Hubble observability, and optional kube-proxy replacement.
- Plan kernel compatibility, BPF map capacity, routing mode, MTU, source IP/SNAT behavior, and service-mesh integration.

### Calico

- Calico can be used with AWS VPC CNI for NetworkPolicy enforcement; this does not solve VPC Pod IP exhaustion by itself.
- Calico CNI with Calico IPAM and VXLAN can allocate Pod IPs from an independent Pod CIDR, reducing Pod consumption of VPC IPv4 space.
- Overlay traffic uses node IPs for the underlay and encapsulates Pod-to-Pod traffic between nodes.
- Plan CIDR non-overlap, MTU, routing to external networks, and any required control-plane-to-Pod paths.
- Alternate CNIs on EKS require careful compatibility and operational validation. Do not switch IPAM/CNI modes in-place without a documented migration plan.

**Decision:** if direct VPC-routable Pod IPs are required, prefer dedicated Pod subnets with VPC CNI or evaluate Cilium AWS ENI. If reducing VPC IPv4 consumption is more important and overlay trade-offs are acceptable, evaluate Calico or Cilium overlay in a separate test cluster.

## 7. NAT Gateway cost and private AWS connectivity

CNI selection does not inherently reduce NAT Gateway charges. NAT cost is driven by traffic volume, NAT hourly/data-processing charges, and cross-AZ routing.

### First measure

Use Cost Explorer/CUR to inspect NAT Gateway hours and bytes. Use CloudWatch NAT metrics and VPC Flow Logs to identify source workloads, destination services, data volume, and cross-AZ paths.

Classify egress:

1. AWS services.
2. Internal enterprise services and other VPCs.
3. Public internet / external SaaS APIs.
4. Unnecessary or repeatable traffic that could be cached or eliminated.

### VPC endpoints

For S3 and DynamoDB, use **Gateway VPC Endpoints** (not “Gateway Interfaces”). Associate them with the route tables used by the private subnets. They add prefix-list routes and do not require endpoint ENIs or private subnet IPs.

For services such as ECR API, ECR Docker registry, STS, CloudWatch Logs, Secrets Manager, and KMS, evaluate **Interface VPC Endpoints**. Interface endpoints have hourly and data-processing charges; compare them with avoided NAT costs.

For ECR image pulls, validate both ECR API and Docker registry endpoints and the S3 path used for image layers.

Endpoint validation checklist:

- Correct VPC and endpoint service/region.
- Correct private route-table association for gateway endpoints.
- Private DNS enabled where appropriate for interface endpoints.
- Endpoint policy permits required actions.
- IAM and resource policies (including S3 bucket policy) permit the request.
- Security groups allow interface endpoint traffic.
- DNS and application connectivity tested from private workloads.

### NAT topology

One NAT Gateway shared across multiple AZs may create cross-AZ data-transfer charges and an AZ dependency. One NAT Gateway per AZ improves AZ-local routing and resilience but increases fixed hourly charges. A central egress VPC may simplify inspection but introduces routing, cross-AZ, and Transit Gateway cost trade-offs.

Choose based on measured traffic and resilience requirements, not a blanket rule.

### IPv6

Evaluate dual-stack or IPv6 for longer-term IPv4 pressure. IPv6 egress can use an egress-only Internet Gateway for IPv6 destinations. IPv4-only external destinations may still require translation (for example DNS64/NAT64) or IPv4 egress. Check EKS IPv6 and CNI feature constraints before selecting it.

## 8. PostgreSQL degradation after application deployment

### Incident scenario

A new application version is deployed to EKS and PostgreSQL becomes degraded. Start with customer impact and deployment correlation; do not assume the database engine is the root cause.

### Investigation order

1. **Impact and timeline:** API 5xx, p95/p99 latency, throughput, read/write errors, affected services, deployment timestamp.
2. **Changes:** SQL/ORM changes, N+1 query patterns, schema migrations, indexes, transaction scope, connection-pool settings, retries, request volume, background jobs.
3. **Connections:** active/idle/idle-in-transaction sessions, per-application connections, connection pool multiplication across replicas, leaks, max_connections.
4. **Queries:** top SQL by total time/calls/mean execution time, slow query changes, execution plans, sequential scans, joins, row counts, parameter sensitivity.
5. **Locks:** blocked sessions, long transactions, deadlocks, DDL locks, transaction ordering.
6. **Resources:** CPU, memory, cache behavior, IOPS, storage latency, throughput, free storage, WAL generation.
7. **Replication:** replica lag, replication slots, retained WAL, read routing and consistency.

Useful SQL:

~~~sql
SELECT state, count(*)
FROM pg_stat_activity
GROUP BY state
ORDER BY count(*) DESC;

SELECT count(*) AS current_connections
FROM pg_stat_activity;

SELECT
  pid,
  now() - query_start AS duration,
  state,
  wait_event_type,
  wait_event,
  query
FROM pg_stat_activity
WHERE state <> 'idle'
ORDER BY duration DESC;

SELECT
  blocked.pid AS blocked_pid,
  blocking.pid AS blocking_pid,
  blocked.query AS blocked_query,
  blocking.query AS blocking_query
FROM pg_stat_activity blocked
JOIN pg_stat_activity blocking
  ON blocking.pid = ANY(pg_blocking_pids(blocked.pid));
~~~

If pg_stat_statements is enabled:

~~~sql
SELECT queryid, calls, mean_exec_time, total_exec_time, rows, query
FROM pg_stat_statements
ORDER BY total_exec_time DESC
LIMIT 10;
~~~

Use EXPLAIN (ANALYZE, BUFFERS) carefully because ANALYZE executes the query. Prefer a safe replica or controlled investigation for expensive statements.

### Kubernetes and hosting layer

For PostgreSQL on EKS, inspect Pod restarts, OOMKilled, CPU throttling, PVC capacity/latency, node pressure, scheduling, probes, and network/DNS. For RDS/Aurora, use CloudWatch and Performance Insights/Database Insights, plus EKS-to-database DNS, security group, route, and connection checks.

### Mitigation and prevention

- If the new release is clearly responsible and impact is severe, roll back or contain the application workload while preserving database state.
- Do not restart PostgreSQL without evidence; preserve diagnostic evidence.
- Do not blindly increase connection pools; this can worsen database saturation.
- Optimise query patterns, pool sizing, transaction scope, indexes, and retry behavior.
- Add database performance regression tests, progressive rollout gates, and dashboards for connections, DB load, waits, query latency, and application SLOs.

## 9. Interview-ready summary

When an EKS or database incident follows a deployment, correlate the release timeline with customer impact, platform telemetry, and dependency metrics. Protect the service first, then isolate whether the cause is application behavior, Kubernetes capacity, network/IPAM, database connections, query regression, locks, or storage. Use reversible mitigations, preserve evidence, validate recovery against SLOs, and convert the root cause into deployment gates, capacity checks, observability, and tested runbooks.

## 10. Further reading

- [Amazon EKS best practices: cluster upgrades](https://docs.aws.amazon.com/eks/latest/best-practices/cluster-upgrades.html)
- [Update an existing EKS cluster](https://docs.aws.amazon.com/eks/latest/userguide/update-cluster.html)
- [Amazon VPC CNI custom networking](https://docs.aws.amazon.com/eks/latest/userguide/cni-custom-network.html)
- [Cilium documentation](https://docs.cilium.io/)
- [Calico on EKS](https://docs.tigera.io/calico/latest/getting-started/kubernetes/managed-public-cloud/eks)
- [AWS VPC endpoints](https://docs.aws.amazon.com/vpc/latest/privatelink/vpc-endpoints.html)
- [PostgreSQL monitoring statistics](https://www.postgresql.org/docs/current/monitoring-stats.html)
