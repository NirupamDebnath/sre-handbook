# Kubernetes interview drills

These prompts are intended for senior SRE and platform engineering interviews. Practise answering out loud. For each answer, explain mechanism, evidence, mitigation, trade-offs, and prevention.

## Architecture and API machinery

1. Walk through what happens after kubectl apply for a Deployment.
2. What is the difference between API server, scheduler, controller manager, kubelet, and runtime?
3. Why is Kubernetes described as declarative and eventually consistent?
4. What are informer caches and work queues used for in common controller implementations?
5. What is etcd quorum, and what are the effects of losing it?
6. Why does a successful API response not prove an application is ready?

## Scheduling and workloads

7. A Pod is Pending in a cluster with Ready nodes. How do you find the cause?
8. Explain requests versus limits for CPU and memory.
9. How do taints/tolerations differ from node affinity?
10. How do topology spread constraints support availability-zone resilience?
11. When would you select Deployment, StatefulSet, DaemonSet, Job, or CronJob?
12. How can liveness probes create a cascading failure?
13. What is the relationship between HPA and node autoscaling?
14. Why can a PDB block a node drain?

## Networking

15. Explain the packet path between Pods on different nodes.
16. How does AWS VPC CNI allocate addresses, and how would you diagnose Pod IP exhaustion?
17. What does kube-proxy do? What changes with an eBPF-based replacement?
18. A Service has no traffic. What do you inspect?
19. How do you troubleshoot intermittent CoreDNS failures?
20. What is the difference between Ingress and Gateway API?
21. How do NetworkPolicy, security groups, and Istio authorization differ?
22. What needs to be designed for cross-cluster connectivity?

## Storage and security

23. Explain PVC binding and CSI attach/mount lifecycle.
24. A PVC is Bound but the Pod cannot start. What next?
25. What do StatefulSets provide, and what do they not provide?
26. Explain authentication, authorization, and admission.
27. How would you provide AWS workload identity without static credentials?
28. How would you enforce restricted Pod security safely across teams?

## Production scenarios

### Scenario A: Pods are healthy but users see 503 responses

Discuss the request path from external load balancer to Gateway/Ingress, Service, EndpointSlice, Pod readiness, application listener, and (where applicable) Istio routing/authorization. Use metrics and logs to identify where the 503 originates. Validate endpoint health and recent config changes before changing replicas.

### Scenario B: New Pods remain Pending during a scale-out

Inspect FailedScheduling Events, requested resources, node allocatable capacity, taints, affinity, topology, quota, PVC constraints, and autoscaler/Karpenter events. Determine whether the cluster lacks capacity or whether Pods are unschedulable because of constraints. Scaling node count will not solve an impossible scheduling rule.

### Scenario C: Cross-node Pod connectivity fails after a node image upgrade

Compare affected and healthy nodes. Check CNI daemon status and logs, node routes, interfaces, MTU, iptables/eBPF dataplane, kernel compatibility, security groups, and cloud routes. Identify whether the failure follows a node, AZ, instance family, or CNI version. Roll back or replace affected capacity only through a safe change plan.

### Scenario D: DNS latency rises across the cluster

Correlate CoreDNS latency, errors, restarts, CPU/memory, request volume, upstream latency, and network drops. Check whether failures affect internal Service names, external names, or both. Evaluate NodeLocal DNSCache if present and verify policy/firewall paths. Avoid blindly increasing CoreDNS replicas without checking the bottleneck.

### Scenario E: A node maintenance operation is blocked

Inspect the eviction error, PDB status, healthy replicas, topology distribution, and replacement capacity. Restore enough healthy capacity or adjust the disruption plan through the approved process. Do not bypass safeguards without understanding availability and stateful data risks.

## Principal Engineer design prompt

**Design a secure, multi-tenant Kubernetes hosting platform on AWS for multiple application teams.**

Cover:

- Account/VPC and cluster boundaries; single versus multiple clusters.
- EKS control plane and managed node groups or Karpenter.
- VPC CNI, subnet/IP planning, DNS, ingress, egress, and cross-cluster routing.
- Namespace tenancy, RBAC, workload identity, network policy, admission and secrets.
- GitOps, Terraform, Helm/Kustomize, image scanning and artifact provenance.
- Observability: metrics, logs, traces, audit, SLOs and platform health.
- Upgrades, node images, version skew, canary and rollback.
- Backup/restore, regional failure, DR, RPO/RTO and tested runbooks.
- Cost allocation, quotas, capacity planning, and developer self-service.
- Platform ownership, support model, onboarding, documentation, and change governance.

Explain the trade-offs. A strong answer does not claim that one cluster-per-team or one shared cluster is universally best; it defines decision criteria such as isolation, regulatory boundaries, blast radius, operational overhead, and utilization.

## Answer evaluation rubric

Score each answer from 1 to 5:

| Dimension | What strong performance looks like |
|---|---|
| Accuracy | Correct component responsibilities and mechanics |
| Depth | Explains why/how, not just definitions |
| Troubleshooting | Uses evidence and a systematic decision tree |
| Reliability | Covers blast radius, rollback, resilience, and recovery |
| Security | Includes identity, least privilege, policy, and supply chain |
| Leadership | Explains standards, trade-offs, communication, and ownership |

Aim for concise answers first, then expand when the interviewer probes. Use real examples only when they reflect work you actually performed.
