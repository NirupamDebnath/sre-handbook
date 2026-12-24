# Istio ingress gateway with AWS Network Load Balancer on EKS

This guide configures an Istio ingress gateway behind an AWS Network Load Balancer (NLB) on Amazon EKS. It covers the AWS Load Balancer Controller, IP and instance targets, TLS, source IP handling, health checks, validation, troubleshooting and production readiness.

The primary example uses **AWS Load Balancer Controller + NLB IP targets**. Pin and validate compatible EKS, Kubernetes, controller, CNI and Istio versions before deploying.

## 1. Architecture and packet path

~~~mermaid
flowchart LR
  C[Client or CloudFront] --> NLB[AWS Network Load Balancer]
  NLB -->|IP target: gateway Pod IP| GW[Istio ingress gateway Envoy]
  GW --> VS[Gateway and VirtualService routing]
  VS --> SVC[Kubernetes Service]
  SVC --> SIDE[Destination Pod Envoy sidecar]
  SIDE --> APP[Application container]
~~~

With IP targets, the NLB target group registers ingress-gateway Pod IPs. The inbound NLB-to-gateway hop does not traverse a worker-node NodePort or Kubernetes Service forwarding. The controller still uses Kubernetes Service and EndpointSlice data to discover gateway endpoints.

### IP targets versus instance targets

| Mode | NLB target | Packet path | Main considerations |
|---|---|---|---|
| IP | Gateway Pod IP | NLB → gateway Pod | Direct path; requires routable Pod IPs and compatible CNI |
| Instance | Worker node | NLB → NodePort → Service dataplane → gateway Pod | Extra hop; node security groups and NodePort health matter |

For a new EKS design using Amazon VPC CNI, IP targets are usually a good default. Instance targets may be appropriate when Pod IP targets are not supported by the selected CNI or network architecture.

## 2. Prerequisites

Before creating the gateway Service, verify:

1. EKS cluster and worker nodes are healthy.
2. Amazon VPC CNI is installed and healthy when using VPC-routable Pod IP targets.
3. AWS Load Balancer Controller (LBC) is installed with required IAM permissions.
4. Controller identity uses IRSA or EKS Pod Identity; do not use static AWS credentials.
5. Appropriate public subnets exist for an internet-facing NLB, or private subnets for an internal NLB.
6. Subnet discovery tags or explicit subnet selection are configured.
7. Security groups, NACLs and routes permit NLB-to-gateway traffic and health checks.
8. Istio control plane and gateway chart versions match.
9. DNS and certificates are available for the intended hostname.

### AWS Load Balancer Controller

Install or upgrade the controller using the official EKS instructions for the cluster's region, IAM model and controller version. It needs permissions to create and reconcile ELBv2 load balancers, listeners, target groups, security groups and related resources.

Verify:

~~~bash
kubectl get deployment aws-load-balancer-controller -n kube-system
kubectl logs deployment/aws-load-balancer-controller -n kube-system
~~~

Do not mix controller ownership models. EKS Auto Mode has its own load-balancing integration and annotation support; first establish which controller owns the Service.

## 3. Install Istio and the ingress gateway

This example uses Istio Helm charts. Pin all chart versions to the same approved Istio release.

~~~bash
helm repo add istio https://istio-release.storage.googleapis.com/charts
helm repo update

kubectl create namespace istio-system

helm upgrade --install istio-base istio/base \
  --namespace istio-system \
  --version <ISTIO_VERSION> \
  --set defaultRevision=default

helm upgrade --install istiod istio/istiod \
  --namespace istio-system \
  --version <ISTIO_VERSION> \
  --wait

kubectl create namespace istio-ingress
~~~

### Gateway Helm values for NLB IP targets

Save as istio-ingress-nlb-values.yaml:

~~~yaml
service:
  type: LoadBalancer
  annotations:
    service.beta.kubernetes.io/aws-load-balancer-type: "external"
    service.beta.kubernetes.io/aws-load-balancer-nlb-target-type: "ip"
    service.beta.kubernetes.io/aws-load-balancer-scheme: "internet-facing"
    service.beta.kubernetes.io/aws-load-balancer-attributes: "load_balancing.cross_zone.enabled=true"
    service.beta.kubernetes.io/aws-load-balancer-healthcheck-protocol: "HTTP"
    service.beta.kubernetes.io/aws-load-balancer-healthcheck-port: "15021"
    service.beta.kubernetes.io/aws-load-balancer-healthcheck-path: "/healthz/ready"

  ports:
    - name: status-port
      port: 15021
      targetPort: 15021
      protocol: TCP
    - name: http2
      port: 80
      targetPort: 8080
      protocol: TCP
    - name: https
      port: 443
      targetPort: 8443
      protocol: TCP

autoscaling:
  enabled: true
  minReplicas: 3
  maxReplicas: 10
  targetCPUUtilizationPercentage: 70

podDisruptionBudget:
  minAvailable: 2

resources:
  requests:
    cpu: 500m
    memory: 512Mi
  limits:
    memory: 1Gi
~~~

Install the gateway chart:

~~~bash
helm upgrade --install istio-ingressgateway istio/gateway \
  --namespace istio-ingress \
  --version <ISTIO_VERSION> \
  --values istio-ingress-nlb-values.yaml \
  --wait
~~~

**Version note:** Chart values and defaults can change. Render the chart before applying it and inspect the generated Service, Deployment, ports, labels and annotations:

~~~bash
helm template istio-ingressgateway istio/gateway \
  --namespace istio-ingress \
  --version <ISTIO_VERSION> \
  --values istio-ingress-nlb-values.yaml
~~~

Confirm the rendered gateway Service exposes port 15021 and the gateway Pods listen on it. Adapt the values to the selected chart version rather than assuming keys are universal.

### Why the annotations matter

| Annotation | Purpose |
|---|---|
| aws-load-balancer-type: external | Selects AWS Load Balancer Controller ownership for a new Service |
| aws-load-balancer-nlb-target-type: ip | Registers gateway Pod IPs as NLB targets |
| aws-load-balancer-scheme: internet-facing | Creates a public NLB; use internal for private ingress |
| aws-load-balancer-attributes | Enables cross-zone load balancing |
| aws-load-balancer-healthcheck-protocol | Selects HTTP health checks |
| aws-load-balancer-healthcheck-port | Uses the gateway status port |
| aws-load-balancer-healthcheck-path | Checks gateway readiness |

For new AWS Load Balancer Controller Services, use external plus the target-type annotation. The older aws-load-balancer-type: nlb pattern should not be copied blindly into an IP-target design.

**Important:** Do not change load-balancer-type or target-type annotations on an already provisioned Service expecting an in-place conversion. AWS documents these as creation-time choices. Create a replacement Service/NLB and migrate traffic, or recreate the Service during a controlled maintenance procedure.

## 4. Verify NLB creation and target registration

Wait for the Service to receive an AWS hostname:

~~~bash
kubectl get svc -n istio-ingress istio-ingressgateway -w
kubectl describe svc -n istio-ingress istio-ingressgateway
~~~

Inspect the generated NLB:

~~~bash
aws elbv2 describe-load-balancers \
  --query 'LoadBalancers[*].[LoadBalancerName,Type,Scheme,DNSName,State.Code]'

aws elbv2 describe-target-groups \
  --query 'TargetGroups[*].[TargetGroupName,TargetType,Port,Protocol,HealthCheckProtocol,HealthCheckPort,HealthCheckPath]'

aws elbv2 describe-target-health \
  --target-group-arn <TARGET_GROUP_ARN>
~~~

Expected for IP target mode:
- Target type is ip.
- Registered target addresses correspond to ingress-gateway Pod IPs.
- Target ports correspond to gateway Service target ports.
- Health checks are healthy.
- NLB spans the intended AZs/subnets.

Check Kubernetes endpoint discovery:

~~~bash
kubectl get pods -n istio-ingress -o wide
kubectl get endpointslice -n istio-ingress \
  -l kubernetes.io/service-name=istio-ingressgateway
~~~

If targets are missing, investigate controller logs, Service selectors, EndpointSlices, Pod readiness, subnet discovery, security groups, IAM permissions and CNI reachability.

## 5. Configure Istio Gateway and VirtualService

The NLB exposes the gateway. Istio Gateway and VirtualService resources define how the gateway accepts and routes application traffic.

For TLS termination at Istio, create a TLS Secret in the gateway workload namespace:

~~~bash
kubectl create secret tls app-example-com-tls \
  --cert=fullchain.pem \
  --key=privkey.pem \
  --namespace istio-ingress
~~~

Example Gateway:

~~~yaml
apiVersion: networking.istio.io/v1
kind: Gateway
metadata:
  name: app-gateway
  namespace: istio-ingress
spec:
  selector:
    istio: ingressgateway
  servers:
    - port:
        number: 80
        name: http
        protocol: HTTP
      hosts:
        - app.example.com
      tls:
        httpsRedirect: true
    - port:
        number: 443
        name: https
        protocol: HTTPS
      tls:
        mode: SIMPLE
        credentialName: app-example-com-tls
      hosts:
        - app.example.com
~~~

Example VirtualService:

~~~yaml
apiVersion: networking.istio.io/v1
kind: VirtualService
metadata:
  name: app-route
  namespace: application
spec:
  hosts:
    - app.example.com
  gateways:
    - istio-ingress/app-gateway
  http:
    - route:
        - destination:
            host: app.application.svc.cluster.local
            port:
              number: 8080
~~~

Apply and verify:

~~~bash
kubectl apply -f app-gateway.yaml
kubectl apply -f app-virtualservice.yaml
istioctl analyze -A
istioctl proxy-status
~~~

The Gateway selector must match the actual labels on the ingress gateway Pods. The VirtualService destination must use the real Kubernetes Service FQDN and Service port.

## 6. TLS termination choices

Choose the TLS boundary intentionally.

### Pattern A: NLB TCP pass-through; Istio terminates TLS

~~~text
Client HTTPS
    |
NLB TCP :443
    |
Istio Gateway :8443
    |
TLS termination using Istio Gateway credential
    |
Application route
~~~

This is a common choice when Istio should own certificate selection, SNI routing and TLS policy. Configure an NLB TCP listener on 443 and the Istio Gateway HTTPS listener.

### Pattern B: NLB TLS listener terminates TLS

~~~text
Client HTTPS
    |
NLB TLS listener :443 (ACM certificate)
    |
TCP to gateway
    |
Gateway receives decrypted HTTP
~~~

The NLB owns the public certificate and terminates viewer TLS. Configure the target protocol and gateway listener consistently. Do not configure the gateway to expect HTTPS on a backend connection that the NLB has already decrypted to plaintext.

### Pattern C: TLS termination and re-encryption

Terminate TLS at the NLB and establish a separate TLS connection to the gateway. Configure the target protocol, gateway listener and certificate validation deliberately. Verify that the selected NLB listener/target protocol combination supports the intended behavior.

For CloudFront in front of an NLB, validate custom-origin HTTPS behavior, origin hostname/SNI, certificate SAN, origin port and origin protocol. For TCP pass-through, the certificate presented by the Istio gateway must match the hostname CloudFront uses for the HTTPS origin connection.

## 7. Client source IP and PROXY protocol

Do not assume the application always sees the original viewer IP. The observed address depends on NLB target type, target-group attributes, protocol, proxy layers and Kubernetes Service traffic policy.

Options include:

1. **NLB client IP preservation:** verify whether the selected target type/protocol supports it and configure the target-group attribute where applicable.
2. **PROXY protocol v2:** NLB can prepend connection metadata. If enabled, Envoy must be configured to parse it.
3. **Forwarded HTTP headers:** when CloudFront or another HTTP proxy is present, use trusted X-Forwarded-For and related headers and configure trusted proxy hops correctly.

If enabling PROXY protocol v2:
- Enable it on the NLB target group using supported AWS Load Balancer Controller configuration.
- Configure Istio/Envoy gateway topology to parse PROXY protocol.
- Ensure all traffic reaching that listener sends the protocol header.
- Do not enable PROXY protocol on the NLB without configuring the receiver; Envoy may interpret the header as invalid application traffic.
- Test the full path, including CloudFront, before production.

Example Istio proxy configuration (apply through the supported gateway Pod annotation or mesh configuration mechanism for the installed Istio version):

~~~yaml
proxy.istio.io/config: |
  {"gatewayTopology":{"proxyProtocol":{}}}
~~~

Use the official Istio PROXY protocol guidance for the exact version and deployment model.

## 8. Security controls

For an internet-facing NLB:
- Use public subnets only for the NLB; keep worker nodes and application Pods in private subnets where possible.
- Restrict inbound ports to required listener ports.
- Restrict origin access to CloudFront origin-facing traffic when CloudFront is the only intended public entry point. Use a supported managed prefix-list/security-group design or another origin-authentication control.
- Do not expose the Kubernetes API publicly without a separate security requirement and controls.
- Apply Istio AuthorizationPolicy and workload mTLS according to service trust boundaries.
- Use least-privilege IAM for the AWS Load Balancer Controller.
- Enable flow logs and relevant CloudWatch metrics where supported.
- Keep certificates and private keys in an approved secret-management process; do not commit them to Git.

For an internal NLB, use private subnets and private DNS/connectivity. Validate routes, security groups and source networks from every client location.

## 9. High availability and capacity

- Run multiple gateway replicas across AZs and nodes.
- Use topology spread constraints or anti-affinity so replicas do not collapse onto one node/AZ.
- Configure an HPA based on measured CPU or suitable custom metrics.
- Configure a PDB that permits planned maintenance but does not block every eviction.
- Ensure each AZ has sufficient gateway and node capacity.
- Enable cross-zone load balancing when appropriate.
- Configure deregistration delay/connection draining to match request duration and long-lived connection behavior.
- Test gateway rolling upgrades and node drains.
- Monitor NLB healthy/unhealthy target counts, reset counts, active flows, processed bytes and gateway Envoy metrics.

An NLB health check only verifies the configured gateway health endpoint. It does not prove that Istio has a valid route or that application upstreams are healthy.

## 10. Troubleshooting

### Service has no external hostname

~~~bash
kubectl describe svc istio-ingressgateway -n istio-ingress
kubectl logs deployment/aws-load-balancer-controller -n kube-system
kubectl get events -n istio-ingress --sort-by=.lastTimestamp
~~~

Check:
- AWS Load Balancer Controller is installed and healthy.
- Controller IAM permissions and identity.
- Service annotations and Service type.
- Subnet discovery and subnet tags.
- Available subnet IPs and AWS quotas.
- Controller ownership; avoid mixing EKS Auto Mode and AWS Load Balancer Controller annotations.

### NLB exists but targets are unhealthy

~~~bash
kubectl get pods -n istio-ingress -o wide
kubectl get svc istio-ingressgateway -n istio-ingress -o yaml
kubectl get endpointslice -n istio-ingress
~~~

Check:
- Registered Pod IPs and ports.
- Gateway Pod readiness.
- Health-check port 15021 and path /healthz/ready.
- Security groups and network ACLs.
- NLB-to-Pod subnet routing.
- CNI IP reachability.
- Whether the gateway Service exposes the status port used by the health check.

### NLB targets are healthy but application requests fail

~~~bash
istioctl analyze -A
istioctl proxy-status
istioctl proxy-config listeners <gateway-pod> -n istio-ingress
istioctl proxy-config routes <gateway-pod> -n istio-ingress
istioctl proxy-config clusters <gateway-pod> -n istio-ingress
istioctl proxy-config endpoints <gateway-pod> -n istio-ingress
kubectl get svc,endpointslice -n application
~~~

Investigate Gateway host/listener configuration, VirtualService binding, destination FQDN/port, endpoint readiness, mTLS, AuthorizationPolicy, NetworkPolicy and application health.

### Client IP is unexpected

- Inspect NLB target-group attributes and target type.
- Confirm whether PROXY protocol is enabled on the NLB and parsed by Envoy.
- Inspect trusted proxy-hop configuration for X-Forwarded-For.
- Remember that with CloudFront in front, the TCP peer observed by the gateway may be a CloudFront origin-facing address rather than the end viewer address.

## 11. Production checklist

- [ ] AWS Load Balancer Controller is installed with least-privilege IAM.
- [ ] Controller ownership is unambiguous.
- [ ] NLB target type is explicitly ip or instance.
- [ ] NLB scheme and subnets are correct.
- [ ] Gateway replicas are distributed across AZs.
- [ ] NLB target health checks are healthy.
- [ ] Listener ports and TLS termination points are documented.
- [ ] Client IP and PROXY protocol behavior is tested end to end.
- [ ] CloudFront origin hostname, SNI and certificate are correct if CloudFront is used.
- [ ] Gateway and application routes are validated.
- [ ] mTLS and authorization policies are tested.
- [ ] Node drain and gateway rollout are tested.
- [ ] NLB, gateway and application metrics/alerts are configured.
- [ ] Rollback to the previous ingress endpoint is documented.

## 12. Interview explanation

> I expose the Istio ingress gateway through a Kubernetes LoadBalancer Service. On EKS I use the AWS Load Balancer Controller and annotate that Service with aws-load-balancer-type: external and aws-load-balancer-nlb-target-type: ip to provision an NLB with Pod IP targets. The NLB forwards TCP traffic directly to the gateway Envoy Pods. Istio Gateway configures listeners and TLS, while VirtualService routes requests to application Services. I validate target health separately from Envoy route and upstream health. I also explicitly design source-IP handling, PROXY protocol, security groups, multi-AZ gateway replicas and connection draining.

## References

- [Amazon EKS: Network Load Balancing](https://docs.aws.amazon.com/eks/latest/userguide/network-load-balancing.html)
- [Amazon EKS: Load balancing best practices](https://docs.aws.amazon.com/eks/latest/best-practices/load-balancing.html)
- [AWS Load Balancer Controller: Service annotations](https://kubernetes-sigs.github.io/aws-load-balancer-controller/latest/guide/service/annotations/)
- [AWS Load Balancer Controller: Installation](https://docs.aws.amazon.com/eks/latest/userguide/lbc-helm.html)
- [Istio: Ingress gateways](https://istio.io/latest/docs/tasks/traffic-management/ingress/ingress-control/)
- [Istio: Ingress source IP and PROXY protocol](https://istio.io/latest/docs/tasks/security/authorization/authz-ingress/)
- [Istio Helm installation](https://istio.io/latest/docs/setup/install/helm/)
