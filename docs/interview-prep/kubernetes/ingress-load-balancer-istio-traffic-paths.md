# Kubernetes ingress traffic paths: load balancer to Pod, with and without Istio

This guide explains the packet and request path from an AWS load balancer to an application Pod. It distinguishes AWS target types, Kubernetes Service forwarding, Istio ingress gateways, sidecars, ambient mode and eBPF dataplanes. For an implementation walkthrough with AWS Load Balancer Controller annotations, NLB target groups, Istio Helm values, TLS and troubleshooting, see [Istio ingress gateway with AWS NLB](istio-ingress-aws-nlb.md).

The diagrams are logical paths. The exact hops depend on the AWS Load Balancer Controller configuration, target type, CNI, kube-proxy replacement, protocol and mesh mode.

## 1. Start with the two AWS target types

### Instance targets

With an ALB or NLB target group using `instance` targets, the load balancer registers worker nodes. Traffic is sent to a NodePort on a registered node; the Kubernetes Service dataplane forwards it to a selected endpoint Pod.

```mermaid
flowchart LR
  C[Client] --> LB[AWS ALB or NLB]
  LB --> NP[Worker node NodePort]
  NP --> DP[Kubernetes Service dataplane]
  DP --> POD[Ready endpoint Pod]
  POD --> APP[Application container]
```

- ALB is Layer 7 for HTTP/HTTPS; NLB is Layer 4 for TCP/UDP or TLS listeners.
- The Service is commonly configured as `NodePort` or `LoadBalancer` with a NodePort allocated.
- kube-proxy (iptables or IPVS mode) or a replacement dataplane implements Service forwarding. kube-proxy programs rules; it is not normally a userspace proxy on every packet.
- Depending on the dataplane and external traffic policy, forwarding may preserve or SNAT the source address and may select a Pod on another node.

### IP targets

With IP targets, the load balancer registers Pod IP addresses and sends traffic directly to those addresses. This removes the NodePort hop from the ingress path.

```mermaid
flowchart LR
  C[Client] --> LB[AWS ALB or NLB]
  LB --> IP[Pod IP target]
  IP --> POD[Application Pod]
  POD --> APP[Application container]
```

- For AWS Load Balancer Controller, ALB IP target mode is commonly used with Kubernetes Ingress; NLB IP target mode can be used for Services.
- The Pod must be reachable from the load balancer subnets and security groups, and target registration/health checks must be correct.
- IP target mode does not mean Kubernetes Service forwarding is used for each inbound packet. The controller can still use Service and EndpointSlice data to discover and register targets.
- Target type is an important design choice: instance targets use node/NodePort forwarding; IP targets route to Pod IPs.

## 2. Istio sidecar mode: the normal ingress-gateway path

In a common Istio deployment, the AWS load balancer targets the Istio ingress-gateway Service. The gateway is a separate Envoy workload; it is not the sidecar of the application Pod.

```mermaid
flowchart LR
  C[Client] --> LB[AWS ALB or NLB]
  LB -->|instance: NodePort| SVC[Gateway Service]
  LB -->|IP: Gateway Pod IP| GW[Ingress Gateway Envoy]
  SVC --> GW
  GW -->|route to destination Pod IP| SIDE[Destination Pod Envoy sidecar]
  SIDE --> APP[Application container]
```

The request path is:

1. Client resolves the public hostname and connects to the AWS load balancer.
2. The load balancer forwards to the gateway Service using either instance targets (NodePort path) or IP targets (gateway Pod IP path).
3. The ingress-gateway Envoy accepts the connection and applies its listener, TLS, host and route configuration.
4. Istio routing selects a Kubernetes service destination and endpoint. The gateway Envoy opens an upstream connection to the destination Pod IP.
5. On the destination Pod, the sidecar Envoy intercepts inbound traffic (subject to the Pod's interception and port-exclusion configuration), applies mesh policy and forwards to the application container.
6. The application response returns through the sidecar and gateway to the client.

**Important:** the gateway routes to the destination Pod IP; the destination sidecar intercepts the inbound connection before the application. Do not describe the sidecar as a hop after the application Pod.

### What each Istio resource controls

| Resource | Responsibility |
|---|---|
| `Gateway` | Declares gateway listeners, ports, protocols, hosts and TLS settings. |
| `VirtualService` | Defines host/path/header routing and destination selection, bound to a gateway and/or mesh. |
| `DestinationRule` | Defines destination subsets, load balancing, connection pools, outlier detection and TLS policy. |
| `PeerAuthentication` | Sets inbound mTLS requirements for workloads. |
| `AuthorizationPolicy` | Allows or denies requests based on workload identity and request attributes. |
| `Service` / `EndpointSlice` | Provide service identity, ports and ready endpoint discovery to Kubernetes and mesh components. |

A DestinationRule subset only works when its label selector matches actual destination Pods. A route to the wrong service port or an empty/mismatched subset can leave Envoy without a usable upstream.

## 3. Direct load balancer to application Pod while sidecars are enabled

It is possible to expose an application Service directly through an ALB/NLB IP target group even when the application Pods have Istio sidecars.

```mermaid
flowchart LR
  C[Client] --> LB[AWS load balancer]
  LB -->|Pod IP target| SIDE[Destination Pod Envoy sidecar]
  SIDE --> APP[Application container]
```

The load balancer bypasses the Istio ingress-gateway workload and its centralized ingress routing. However, if traffic enters a correctly intercepted sidecar port, the destination sidecar may still enforce applicable workload-level mesh behavior.

This is not equivalent to the normal gateway path:
- Gateway-level host/path routing, gateway authentication and gateway policies are not automatically applied.
- The application Pod's sidecar may still apply inbound mTLS and authorization policy.
- Network exposure, source identity, TLS termination and policy boundaries must be designed deliberately.
- Do not assume that ALB TLS termination automatically creates Istio mTLS on the gateway-to-workload leg. Configure and verify each TLS hop independently.

## 4. Istio ambient mode

Ambient mode replaces per-Pod sidecars with node-level ztunnel proxies for L4 secure connectivity, and optional waypoint proxies for L7 processing.

```mermaid
flowchart LR
  C[Client] --> LB[AWS load balancer]
  LB --> GW[Istio ingress gateway]
  GW --> ZT[ztunnel on destination node]
  ZT --> POD[Application Pod]
```

For L7 waypoint processing:

```mermaid
flowchart LR
  C[Client] --> LB[AWS load balancer]
  LB --> GW[Istio ingress gateway]
  GW --> ZT[ztunnel]
  ZT --> WP[Waypoint Envoy]
  WP --> POD[Application Pod]
```

- ztunnel is a node-level DaemonSet proxy and provides core L4 secure connectivity and identity.
- A waypoint is an Envoy proxy used when L7 features/policies are required for ambient workloads.
- Whether traffic traverses a waypoint depends on ambient enrollment, service/waypoint attachment and the applicable routing/policy configuration.
- Ambient mode does not eliminate the need to reason about the AWS load balancer target type and gateway exposure.

## 5. What changes with Cilium/eBPF instead of kube-proxy?

A Cilium kube-proxy replacement can implement Kubernetes Service load balancing and forwarding with eBPF programs rather than kube-proxy-managed iptables/IPVS rules.

| Path element | What changes? |
|---|---|
| AWS ALB/NLB target registration | Does not inherently change. Instance vs IP target behavior remains. |
| NodePort / ClusterIP Service forwarding | eBPF can replace kube-proxy's iptables/IPVS Service dataplane. |
| Pod-to-Pod routing | Depends on CNI mode, routing/encapsulation and policy configuration. |
| Istio gateway Envoy | Does not disappear because kube-proxy is replaced. |
| Istio sidecar/ambient policy | Remains an independent service-mesh layer; validate CNI and Istio integration requirements. |
| Security policy | Cilium network policy and Istio L7 policy operate at different layers and can complement one another. |

Do not claim that eBPF removes every hop or that it changes the AWS load balancer's target model. It changes how the Kubernetes networking dataplane handles relevant Service and network operations.

## 6. TLS and trust boundaries

Draw the TLS boundaries explicitly. Common patterns include:

1. Client HTTPS → ALB terminates TLS → HTTP to gateway.
2. Client HTTPS → NLB TCP pass-through → gateway terminates TLS.
3. Client HTTPS → ALB terminates TLS → HTTPS re-encryption to gateway.
4. Gateway terminates external TLS → Istio mTLS from gateway Envoy to destination sidecar.
5. End-to-end application TLS where the mesh does not terminate the application protocol.

For every leg, document who presents the certificate, who validates it, the expected SNI/host, and whether traffic is encrypted. ALB TLS termination alone does not prove that the backend hop uses Istio mTLS.

## 7. Troubleshooting: healthy gateway targets but HTTP 503

A healthy ALB target group proves only that the configured gateway target health check succeeds. It does **not** prove that the gateway can route to the application service or that the destination workload is healthy.

### Step 1: Identify who generated the 503

Correlate a request ID or trace ID across the ALB, gateway Envoy, destination sidecar and application logs. Check:
- ALB access logs, listener rules, target health, target-group port/protocol and health-check path/status.
- Gateway Envoy access logs, response code details and response flags.
- Destination sidecar and application logs.

Useful Envoy response flags include:

| Flag | Typical direction for investigation |
|---|---|
| `UH` | No healthy upstream endpoint. Check service endpoints, readiness and cluster health. |
| `UF` | Upstream connection failure. Check reachability, port, TLS and connection errors. |
| `UO` | Upstream connection/resource overflow. Check circuit breakers and capacity. |
| `NR` | No matching route. Check listener, host, Gateway and VirtualService configuration. |
| `UC` | Upstream connection termination. Check resets and upstream lifecycle. |
| `DC` | Downstream connection termination. Check client/LB behavior and connection lifecycle. |

Treat flags as diagnostic clues, not definitive root causes. Confirm with response-code details, logs and live configuration.

### Step 2: Verify Kubernetes service discovery

```bash
kubectl get svc -n <namespace>
kubectl get endpointslice -n <namespace> -l kubernetes.io/service-name=<service>
kubectl get pods -n <namespace> -o wide
kubectl get events -n <namespace> --sort-by=.lastTimestamp
```

Check:
- Service selector matches the intended Pods.
- Service `port` and `targetPort` match the application listener.
- EndpointSlices contain ready endpoints and the expected Pod IPs/ports.
- Pods are Ready; readiness probes and rollout status are healthy.
- NetworkPolicies, security groups for Pods, routes and CNI policy permit the required path.

### Step 3: Inspect Istio configuration and Envoy state

```bash
istioctl proxy-status
istioctl analyze -A
istioctl proxy-config listeners <gateway-pod> -n <gateway-namespace>
istioctl proxy-config routes <gateway-pod> -n <gateway-namespace>
istioctl proxy-config clusters <gateway-pod> -n <gateway-namespace>
istioctl proxy-config endpoints <gateway-pod> -n <gateway-namespace>
```

Then inspect:
- Gateway workload labels and the selector in the Gateway resource.
- VirtualService host, gateway attachment, route match and destination FQDN/port.
- DestinationRule host, subset name and subset label selector.
- Whether the gateway Envoy has healthy endpoints for the selected cluster.
- PeerAuthentication and DestinationRule TLS mode compatibility.
- AuthorizationPolicy decisions and relevant workload identity.
- Envoy listener/route/cluster configuration is synced (not merely that the Kubernetes resources exist).

### Step 4: Verify the load balancer and network leg

For the selected target type, confirm the correct target registration and port:
- Instance target: registered nodes, NodePort, node security group and Service traffic policy.
- IP target: registered gateway Pod IPs, Pod subnet routing, security groups and target health checks.

Also verify listener rules, health-check protocol/path, ALB-to-gateway protocol, gateway Service ports and any source-IP assumptions. For HTTP behind ALB, use forwarded headers such as `X-Forwarded-For` carefully; the source address seen by a workload may not be the original client address.

### Common interpretation

| Observation | What it establishes | What it does not establish |
|---|---|---|
| ALB gateway targets healthy | Gateway target health check passes. | Gateway has a valid route or healthy app upstream. |
| Gateway has a route | Envoy has a route configuration. | Selected cluster has healthy endpoints or can connect. |
| Service exists | Kubernetes Service object exists. | Service has ready endpoints. |
| EndpointSlice has endpoints | Endpoint discovery has candidates. | Network, TLS or authorization permits the connection. |
| Gateway reaches Service A | Gateway-to-A path works. | A-to-B path or B's dependencies work. |

## 8. Useful interview explanation

A concise way to explain the architecture:

> First I clarify the AWS target type. With instance targets, the load balancer sends traffic to a worker-node NodePort and the Kubernetes Service dataplane selects a Pod. With IP targets, the load balancer targets Pod IPs directly, bypassing NodePort forwarding. In a typical Istio ingress design, the target is the ingress-gateway workload; gateway Envoy evaluates the route and connects to a destination Pod IP, where the destination sidecar intercepts inbound traffic before the application. With ambient, ztunnel provides node-level L4 handling and a waypoint provides optional L7 processing. Replacing kube-proxy with eBPF changes the Kubernetes Service dataplane, not the AWS target model or the existence of the Istio gateway.

### Interview scenario

**Scenario:** Internet → AWS ALB → Istio Ingress Gateway → Service A (three replicas) → Service B (three replicas); all application Pods have Istio sidecars. ALB target health is green but users receive HTTP 503.

Answer in this order:
1. Establish whether the 503 is generated by ALB, gateway Envoy, destination Envoy or the application.
2. Correlate one request using request/trace ID and inspect Envoy response flags/details.
3. Verify gateway listener/route/cluster and destination endpoints.
4. Verify Kubernetes Service, EndpointSlice, readiness, ports and selectors.
5. Verify mTLS, AuthorizationPolicy, NetworkPolicy, security groups and CNI path.
6. Check the Service A → Service B leg independently; gateway health says nothing about that internal dependency.

## References

- [AWS Load Balancer Controller: Ingress annotations](https://kubernetes-sigs.github.io/aws-load-balancer-controller/latest/guide/ingress/annotations/)
- [Amazon EKS: Load balancing](https://docs.aws.amazon.com/eks/latest/userguide/network-load-balancing.html)
- [Amazon EKS best practices: networking](https://docs.aws.amazon.com/eks/latest/best-practices/networking.html)
- [Istio: Gateways](https://istio.io/latest/docs/tasks/traffic-management/ingress/ingress-control/)
- [Istio: VirtualService](https://istio.io/latest/docs/reference/config/networking/virtual-service/)
- [Istio: DestinationRule](https://istio.io/latest/docs/reference/config/networking/destination-rule/)
- [Istio: Ambient mode architecture](https://istio.io/latest/docs/ambient/architecture/)
- [Cilium: kube-proxy replacement](https://docs.cilium.io/en/stable/network/kubernetes/kubeproxy-free/)
