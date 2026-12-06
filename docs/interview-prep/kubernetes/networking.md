# Kubernetes networking

## 1. Networking model

Kubernetes networking provides several related capabilities:

1. Pod networking: Pods receive network identities and can communicate according to the cluster's network implementation and policy.
2. Service networking: a stable virtual endpoint selects a changing set of backing Pods.
3. External ingress: traffic enters the cluster through load balancers, Ingress controllers, or Gateway API implementations.
4. Egress: workloads reach external services through node/VPC routing, NAT, proxies, gateways, or other controls.
5. Policy: network policy implementations restrict allowed traffic.

The Kubernetes API defines abstractions; the CNI and dataplane implementation determines how packets are actually configured and forwarded.

## 2. CNI responsibilities

The Container Network Interface is a plugin contract used by runtimes to configure container networking. A CNI implementation may create interfaces, allocate addresses, install routes, and attach policy/dataplane behavior. Exact responsibilities vary by implementation and chained plugins.

### Common models

**Overlay networking:** encapsulates Pod traffic across nodes. It can simplify address management across underlay networks but adds encapsulation overhead and MTU considerations.

**Routed/underlay networking:** routes Pod address ranges through the network fabric or cloud VPC. It can provide direct routability but requires address planning and route/IP capacity.

### AWS VPC CNI

AWS VPC CNI commonly assigns VPC-routable addresses to Pods using ENIs and secondary IPs or prefixes, depending on configuration and instance support.

Operational considerations:
- Subnet free IP capacity can constrain Pod density.
- ENI and address limits depend on instance type and CNI configuration.
- Prefix delegation can improve address allocation efficiency when supported and configured.
- Warm IP/prefix targets trade reserved capacity for allocation latency.
- Security groups for Pods, custom networking, and trunking have specific prerequisites and trade-offs.
- IP exhaustion can leave Pods unable to obtain networking even when CPU and memory are available.

Useful checks (where permissions and tooling allow):

```bash
kubectl get pods -A -o wide
kubectl describe pod <pod> -n <namespace>
kubectl get daemonset -n kube-system
kubectl logs -n kube-system ds/aws-node --all-containers --since=30m
kubectl get nodes -o wide
```

On EKS, correlate Kubernetes evidence with subnet free addresses, ENI limits, VPC CNI logs/metrics, EC2 instance type limits, and VPC route/security configuration.

## 3. Cilium and eBPF

Cilium is a Kubernetes networking, security, and observability platform that uses eBPF in the Linux kernel for dataplane functionality. Depending on configuration, it can provide routing, load balancing, policy enforcement, visibility, and kube-proxy replacement.

Do not assume enabling Cilium automatically removes every kube-proxy dependency: verify the chosen installation mode, feature coverage, kernel requirements, and operational configuration.

Compare based on:
- Cloud integration and Pod IP model.
- Feature requirements (policy, encryption, visibility, service handling).
- Kernel and node-image compatibility.
- Upgrade/support model and troubleshooting skills.
- Performance, MTU, observability, and failure-domain behavior.

## 4. Services and kube-proxy

A Service provides a stable virtual endpoint for a changing set of Pods selected by labels, typically represented through EndpointSlices.

Common types:
- ClusterIP: internal virtual IP.
- NodePort: exposes a port on nodes.
- LoadBalancer: asks an implementation/cloud integration to provision an external or internal load balancer.
- ExternalName: DNS alias behavior rather than Pod endpoint load balancing.

kube-proxy watches Service and EndpointSlice state and programs node-level forwarding rules in modes such as iptables or IPVS, depending on Kubernetes version and configuration. Some dataplanes provide kube-proxy replacement.

Troubleshooting a Service:
1. Check Service selector and ports/targetPort.
2. Check matching Pods and readiness.
3. Check EndpointSlices.
4. Test DNS resolution and direct Pod reachability.
5. Inspect node dataplane rules/logs according to implementation.
6. Check NetworkPolicy, security groups, routes, firewall, and application listener.

```bash
kubectl get svc -n <namespace>
kubectl describe svc <service> -n <namespace>
kubectl get endpointslice -n <namespace> -l kubernetes.io/service-name=<service>
kubectl get pods -n <namespace> --show-labels
```

## 5. CoreDNS and DNS

CoreDNS commonly serves cluster DNS. Pods use DNS configuration (typically supplied through /etc/resolv.conf) to resolve Service names.

Typical Service DNS name:

`<service>.<namespace>.svc.<cluster-domain>`

Troubleshooting sequence:
1. From an affected Pod, inspect /etc/resolv.conf.
2. Resolve the fully qualified Service name and short name.
3. Check the Service and EndpointSlices.
4. Check CoreDNS Pods, Service, logs, resource saturation, and configuration.
5. Validate Pod-to-CoreDNS network reachability and NetworkPolicy.
6. Check node-local DNS cache if deployed.
7. Determine whether failures are name resolution, routing, endpoint selection, or application behavior.

A DNS success does not prove TCP connectivity or application health.

## 6. NetworkPolicy

NetworkPolicy is an API for selecting Pods and specifying allowed ingress/egress traffic. Enforcement requires a network plugin that supports it.

Important semantics:
- Policies are additive: allowed traffic is the union of applicable allow rules.
- A Pod becomes isolated for ingress or egress when selected by a policy of that direction.
- Rules are scoped by selectors, namespaces, ports, and IP blocks.
- DNS egress must be explicitly allowed when egress is isolated.
- Default-deny policies should be introduced with visibility, dependency mapping, and staged rollout.

Kubernetes NetworkPolicy is primarily L3/L4. For identity-aware or L7 policy, use an implementation with appropriate capabilities.

## 7. Ingress and Gateway API

**Ingress** is a Kubernetes API for HTTP(S) routing. It requires an Ingress controller; the resource alone does not implement a data plane.

**Gateway API** provides a more expressive, role-oriented set of APIs for infrastructure providers, cluster operators, and application developers. Resources commonly include GatewayClass, Gateway, and HTTPRoute, with additional protocol-specific route kinds depending on implementation.

Use Gateway API when its richer attachment, listener, route, and policy model is supported by the chosen implementation. Evaluate maturity and feature support for the exact controller/version.

## 8. Egress and cross-cluster connectivity

Egress controls may be implemented with NAT gateways, egress gateways, proxies, firewall appliances, service mesh egress gateways, or CNI capabilities.

Cross-cluster connectivity requires explicit decisions about:
- Pod and Service CIDR overlap.
- Routing and return paths.
- DNS and service discovery.
- Identity and trust boundaries.
- Encryption and authorization.
- Failure isolation and observability.

Do not assume a service mesh alone provides network reachability between clusters. Underlay/overlay routing and mesh discovery/trust configuration must both be designed.

## 9. Troubleshooting matrix

| Symptom | Likely layers to examine |
|---|---|
| Same-node Pods communicate; cross-node fails | CNI routes/encapsulation, node firewall, MTU, security groups, routes |
| Pod cannot obtain IP | CNI logs, IPAM, subnet capacity, ENI/IP limits, prefix delegation |
| Service has no traffic | Selector, readiness, EndpointSlices, targetPort, dataplane |
| DNS fails but direct IP works | Pod resolver, CoreDNS, DNS policy, UDP/TCP 53, NetworkPolicy |
| Ingress unreachable | DNS, load balancer, listener, controller, Gateway/Ingress route, TLS, backend endpoints |
| Egress fails | NetworkPolicy, route table, NAT/proxy, firewall, DNS, destination allowlist |
| Intermittent large-response failures | MTU, fragmentation/PMTUD, encapsulation, conntrack/resource pressure |

## 10. Interview prompts

- Explain the packet path from Pod A on node 1 to Pod B on node 2.
- How does AWS VPC CNI allocate Pod IPs, and how would you investigate IP exhaustion?
- What changes when kube-proxy is replaced by an eBPF dataplane?
- Why can a Service exist but have no usable endpoints?
- How would you debug intermittent CoreDNS failures?
- How do NetworkPolicy, security groups, and Istio authorization differ?
- What must be designed for cross-cluster service connectivity?

## 11. Service objects and usable endpoints

A Service and its backends are separate resources. A Service can have a ClusterIP and resolve through DNS while having no usable endpoints.

Common causes: selector/Pod-label mismatch; no matching Pods or zero replicas; Pods not Ready; terminating endpoints; or a selectorless Service whose EndpointSlices are not managed separately.

```bash
kubectl describe svc <service> -n <namespace>
kubectl get pods -n <namespace> --show-labels
kubectl get endpointslice -n <namespace> -l kubernetes.io/service-name=<service> -o yaml
kubectl get endpoints <service> -n <namespace>
```

Prefer EndpointSlices for current troubleshooting. Inspect addresses and `ready`, `serving`, and `terminating` conditions where present. `Running` does not mean `Ready`. If endpoints exist but traffic fails, inspect targetPort/listener, NetworkPolicy, CNI routing, Service dataplane, security groups, and return path.

## 12. kube-proxy replacement with eBPF

Traditionally, kube-proxy watches Services and EndpointSlices and programs node-level forwarding rules (iptables or IPVS). It is generally not a userspace proxy for every packet; the kernel executes the programmed rules.

With a kube-proxy-replacement dataplane such as Cilium, the agent watches Service state and maintains BPF maps. eBPF programs at supported hooks perform service lookup, backend selection, translation, and forwarding. Depending on configuration, socket-level load balancing can translate ClusterIP during `connect()`, while TC/XDP paths handle packet-level or accelerated dataplane work.

Potential benefits include integrated policy/dataplane and visibility; performance depends on workload and configuration. Validate kernel/CNI compatibility, routing mode, BPF map capacity, source-IP/SNAT/DSR behavior, Service types, and service-mesh interactions. Plan migration and rollback; do not remove kube-proxy until replacement coverage is proven.

Useful Cilium checks (installation-dependent):

```bash
cilium status
cilium connectivity test
hubble observe
```

## 13. Cross-cluster service connectivity

Design network reachability and service discovery separately. A service mesh does not create underlying network routes.

1. Network topology: routable Pod CIDRs or separate networks with gateways; avoid CIDR overlap; validate forward/return routes, MTU, firewalls, and cloud controls.
2. Service discovery: MCS API implementation, Istio multicluster discovery, DNS federation, or global load balancing. An MCS ServiceExport alone does not create VPC routes.
3. Traffic management: local-first/global balancing, active-active/active-passive, health-based failover, connection draining, bounded retries, timeouts, and circuit breakers.
4. Identity/security: workload identity, trust domains, certificate rotation, mTLS, authorization, and least-privilege network paths.
5. Resilience: cluster/gateway/region loss, network partition, stale discovery, failback, and retry amplification.
6. Observability/lifecycle: trace context and telemetry labels by cluster/region; automate onboarding, endpoint cleanup, trust distribution, upgrades, and decommissioning.

Technology roles differ: Transit Gateway/VPC peering/VPN provide network connectivity; Cilium provides CNI/dataplane capabilities; MCS or Istio provides service discovery semantics; Istio can provide workload identity, mTLS, and traffic management; global DNS/load balancers provide global entry-point decisions.

Interview prompt: trace a request from Cluster A to Cluster B, including DNS, routing/gateway, mTLS identity, endpoint selection, return path, and failure behavior.