# Kubernetes production troubleshooting

## 1. Use a layered method

Start from the user-visible symptom and narrow the failure domain. Avoid restarting Pods before collecting evidence unless immediate mitigation is necessary.

1. **Impact:** which applications, users, regions, namespaces, or nodes are affected?
2. **Scope:** one Pod, one node, one zone, one cluster, or all clusters?
3. **Timeline:** correlate deployment changes, node events, cloud changes, and metrics.
4. **Control plane:** API availability, scheduling, controller reconciliation, admission.
5. **Node/runtime:** kubelet, container runtime, node conditions, disk, memory, CPU.
6. **Workload:** image, command, environment, probes, resources, volumes.
7. **Network:** CNI, DNS, Service endpoints, policies, routes, mesh, cloud firewall.
8. **Storage:** PVC, CSI, attachment, mount, backend.
9. **Mitigation:** restore service safely, then investigate root cause.
10. **Prevention:** tests, alerts, capacity, guardrails, runbooks, and change controls.

## 2. First-response commands

```bash
kubectl get nodes -o wide
kubectl get pods -A -o wide
kubectl get events -A --sort-by=.lastTimestamp
kubectl get deploy,rs,ds,sts -A
kubectl get svc,endpointslice -A
kubectl get pvc,pv
kubectl describe pod <pod> -n <namespace>
kubectl logs <pod> -n <namespace> -c <container>
kubectl logs <pod> -n <namespace> -c <container> --previous
kubectl top nodes
kubectl top pods -A --sort-by=cpu
kubectl top pods -A --sort-by=memory
```

Metrics Server is required for kubectl top; it is not a replacement for a full metrics/observability platform.

## 3. Common failure patterns

### Pending Pod

Check:
- FailedScheduling Events.
- Requested CPU/memory versus node allocatable capacity.
- Taints/tolerations, selectors, required affinity, topology spread.
- ResourceQuota and LimitRange.
- PVC binding and volume topology.
- Admission failures and scheduler health.

Mitigation may include correcting constraints, restoring capacity, reducing requests after measurement, or changing quota. Do not simply lower requests without understanding real usage.

### CrashLoopBackOff

Check:
- kubectl logs --previous.
- Exit code and termination reason.
- OOMKilled, CPU throttling, configuration/secret changes.
- Probe thresholds and startup duration.
- Dependency reachability and application startup behavior.

CrashLoopBackOff is a restart backoff state, not the root cause.

### ImagePullBackOff

Check:
- Image repository, tag/digest, and architecture.
- Registry DNS and network reachability.
- Image pull secret or node/workload registry permissions.
- Registry throttling, proxy, and certificate trust.

### Node NotReady

Check:
- Node conditions and Events.
- Kubelet and container-runtime health.
- Disk, memory, PID pressure.
- CNI health and node routes.
- Cloud instance/network status.
- API server connectivity and certificate/time problems.

Consider workload impact and PodDisruptionBudgets before draining or replacing the node.

### Service returns errors or no traffic

Check:
- Service selector and ports.
- EndpointSlices and Pod readiness.
- Container listener and targetPort.
- NetworkPolicy and dataplane.
- Ingress/Gateway route and load balancer health.
- Istio sidecar/ambient policy and destination configuration, if applicable.

### DNS timeout

Check:
- Pod resolver configuration.
- CoreDNS health, capacity, logs, and configuration.
- Network path to DNS Service and endpoints.
- UDP and TCP port 53 policy/firewall.
- NodeLocal DNSCache, if installed.
- Upstream resolver behavior for external names.

## 4. Node pressure and eviction

Kubelet monitors node resources and can evict Pods under memory, disk, or PID pressure. Inspect node conditions, allocated resources, actual usage, container logs, and eviction Events.

Disk pressure may involve image filesystem, container logs, ephemeral storage, or inode exhaustion. Memory pressure is not solved by increasing CPU. Match mitigation to the exhausted resource.

## 5. Safe mitigation

Possible mitigations include:
- Roll back a bad application rollout.
- Shift traffic away from unhealthy instances or zones.
- Scale healthy capacity if dependencies and quotas permit.
- Restore a failed dependency.
- Cordon/drain/replace an unhealthy node using disruption safeguards.
- Disable or roll back a risky configuration/policy change.
- Apply a tested network or admission-policy correction.

Before mitigation, consider data integrity, stateful workloads, PDBs, topology, and blast radius. After mitigation, confirm user-facing success, not merely Pod status.

## 6. Evidence and RCA

Build a timeline using:
- Deployment and GitOps commit history.
- Kubernetes Events and object conditions.
- Application, kubelet, CNI, CSI, and mesh logs.
- Metrics for saturation, latency, errors, restarts, and network.
- Cloud audit/control-plane logs and infrastructure changes.

A good RCA distinguishes trigger, contributing conditions, detection gap, impact, recovery, and preventive actions. Avoid blaming an individual; improve system controls.

## 7. Interview response structure

For a troubleshooting question, answer in this order:

1. Clarify impact and scope.
2. State the first evidence you would collect.
3. Explain the decision tree and likely failure layers.
4. Describe safe mitigation and validation.
5. Explain prevention and observability improvements.

This demonstrates disciplined incident leadership rather than command memorization.

## 8. Intermittent CoreDNS failures: evidence-led decision tree

First classify the symptom: timeout versus `SERVFAIL` versus `NXDOMAIN`; internal versus external names; all clients versus particular Pods/nodes; UDP versus TCP; and time/load correlation.

From an affected Pod:

```bash
cat /etc/resolv.conf
nslookup kubernetes.default.svc.cluster.local
nslookup example.com
dig @<cluster-dns-ip> kubernetes.default.svc.cluster.local A +time=2 +tries=1
dig @<cluster-dns-ip> example.com A +time=2 +tries=1
```

Inspect DNS components:

```bash
kubectl -n kube-system get pods -l k8s-app=kube-dns -o wide
kubectl -n kube-system get svc kube-dns
kubectl -n kube-system get endpointslice -l kubernetes.io/service-name=kube-dns
kubectl -n kube-system logs -l k8s-app=kube-dns --all-containers --since=30m
kubectl top pods -n kube-system
kubectl -n kube-system get configmap coredns -o yaml
```

Compare queries to the kube-dns Service IP with queries to individual CoreDNS Pod IPs, from clients on multiple nodes.

Interpretation:
- Internal and external names both fail: inspect resolver, DNS Service/endpoints, CoreDNS, and Pod-to-DNS network path.
- Internal succeeds but external fails: inspect `forward` configuration and upstream resolver reachability/latency.
- Pod-IP query succeeds but Service-IP query fails: inspect kube-proxy or eBPF Service handling.
- Only clients on one node fail: inspect that node's CNI, routes, firewall, conntrack, and NodeLocal DNSCache if present.
- Failures correlate with load: inspect QPS, latency, CPU throttling, memory/OOM, replica distribution, and query amplification.
- Preserve response codes; `SERVFAIL` and `NXDOMAIN` are not timeouts.

Useful metrics (availability depends on CoreDNS version/plugins): `coredns_dns_requests_total`, `coredns_dns_responses_total`, `coredns_dns_request_duration_seconds`, `coredns_forward_requests_total`, `coredns_forward_request_duration_seconds`, and `coredns_forward_healthcheck_failure_total`.

Investigate resolver search paths and `ndots`: a high threshold can cause an external name to generate several search-domain queries before the absolute lookup, amplifying QPS. Also inspect UDP/TCP 53 policy/firewall behavior, upstream health, forwarding loops (including node stub resolvers), and MTU/large-response issues.

Mitigate based on evidence: add CoreDNS capacity if saturated, reduce avoidable query amplification, use NodeLocal DNSCache where appropriate, repair upstream connectivity, or correct node/dataplane policy. Avoid treating a blind CoreDNS restart as root-cause resolution.

Interview answer structure: scope -> reproduce/classify response -> compare Service and Pod IP paths -> inspect CoreDNS capacity/logs/forwarding -> isolate node/network/upstream -> mitigate -> validate success rate and P95/P99 latency.