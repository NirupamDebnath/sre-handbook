# Kubernetes architecture and API machinery

## 1. Architecture at a glance

A Kubernetes cluster has a **control plane** and one or more **worker nodes**. The control plane exposes and manages the cluster API. Worker nodes host Pods.

### Control-plane components

| Component | Primary responsibility | Operational signals |
|---|---|---|
| kube-apiserver | API endpoint; authentication, authorization, admission, validation, persistence coordination | API availability/latency, 4xx/5xx, request saturation |
| etcd | Durable key-value store for Kubernetes API state | Leader health, disk latency, database size, peer/network health |
| kube-scheduler | Selects a node for each unscheduled Pod | Scheduling latency, Pending Pods, FailedScheduling events |
| kube-controller-manager | Runs controllers that reconcile resources | Controller logs, work-queue depth/latency, reconciliation failures |
| cloud-controller-manager | Integrates cloud-specific node, route, and load-balancer behavior | Cloud API errors, pending load balancers, node initialization |

### Worker-node components

| Component | Primary responsibility |
|---|---|
| kubelet | Watches Pods assigned to its node and ensures their containers are running and healthy |
| Container runtime | Starts and manages containers through the CRI |
| CNI implementation | Configures Pod network interfaces, addresses, and routes according to the plugin design |
| CSI implementation | Connects Kubernetes volumes to storage systems |
| kube-proxy or replacement dataplane | Implements Service virtual-IP forwarding when that implementation is used |

CNI, CSI, and CRI are interfaces/integration points with implementations. Do not describe CNI as the component that starts containers: the runtime performs container lifecycle operations, while the network plugin configures networking.

## 2. What happens after kubectl apply?

For a Deployment manifest, the high-level flow is:

1. kubectl reads the manifest, discovers the API resource, and sends an API request.
2. The API server authenticates the caller and authorizes the requested verb/resource/namespace.
3. Admission processing may mutate or reject the object. Schema and semantic validation are applied.
4. The API server persists the accepted object in etcd and returns the API response.
5. The Deployment controller observes the Deployment and creates or updates a ReplicaSet.
6. The ReplicaSet controller creates Pod objects to meet the requested replica count.
7. The scheduler observes Pods without a node assignment, filters and scores eligible nodes, and binds a selected node.
8. The kubelet on that node observes the assigned Pod and coordinates volume setup, sandbox creation, networking, and container startup through the relevant integrations.
9. Readiness and other status updates are reported through the API.
10. Controllers continue reconciling. The process is asynchronous; the command returning successfully does not prove the application is ready.

### Flow diagram

```mermaid
flowchart TD
  U[kubectl / client] --> A[kube-apiserver]
  A --> AUTH[Authentication and authorization]
  AUTH --> ADM[Admission and validation]
  ADM --> E[(etcd)]
  E --> DC[Deployment controller]
  DC --> RC[ReplicaSet controller]
  RC --> P[Pod object]
  P --> S[kube-scheduler]
  S --> B[Bind Pod to node]
  B --> K[kubelet]
  K --> R[Container runtime]
  K --> CNI[CNI networking]
  K --> CSI[CSI volume operations]
  R --> RUN[Running container]
  RUN --> STATUS[Pod status / readiness]
  STATUS --> A
```

The diagram is conceptual: the scheduler, controllers, kubelet, and API server interact through watches and API operations, not through one synchronous call chain.

## 3. Declarative control loops

A controller compares observed state with desired state and takes actions to reduce the difference.

Example: a ReplicaSet specifies three replicas but only two matching Pods exist. The ReplicaSet controller creates another Pod. If a Pod disappears, reconciliation eventually creates a replacement.

Important properties:

- **Asynchronous:** controllers operate independently and are not a single transaction.
- **Retryable:** transient API or dependency errors are retried.
- **Idempotent:** running reconciliation more than once should converge safely.
- **Level-based:** controllers should reason about current observed state, not rely only on a particular event being delivered exactly once.
- **Observable:** conditions, events, logs, and work-queue metrics help reveal reconciliation failures.

### Watch, cache, work queue, reconcile

Many controllers use informers and caches to watch resource changes, enqueue keys, and invoke reconciliation. A reconcile function typically receives a namespace/name key, fetches current state, compares it to desired state, performs necessary operations, and returns a result that may request another reconcile.

Do not assume every controller has identical internals; controller-runtime is a common framework, not a requirement for all Kubernetes controllers.

## 4. API server and etcd

The API server is the supported interface to cluster state. Components should generally use the Kubernetes API rather than directly reading or modifying etcd.

Key concepts:

- API resources are identified by group, version, resource, namespace, and name.
- resourceVersion supports optimistic concurrency and watch consistency; do not treat it as a human-readable timestamp.
- Updates can conflict when another writer changes the object. Clients should re-read and retry with current state.
- Watches deliver change notifications; clients must handle reconnects and relists.
- etcd health and latency affect API reliability and control-plane responsiveness.

Production considerations:

- Monitor API request latency/error rate and saturation.
- Protect etcd with reliable storage, backups, access controls, and tested restore procedures.
- Avoid unbounded object/event growth and excessive polling.
- Apply request timeouts and retry with backoff in automation.

## 5. Scheduler fundamentals

The scheduler does not start containers. It selects and binds a node for an unscheduled Pod.

At a high level it:
1. Filters nodes that do not satisfy hard constraints.
2. Scores feasible nodes according to configured priorities/plugins.
3. Selects a node and binds the Pod.
4. Records scheduling failures as Events when no node is feasible.

Common causes of Pending:
- Insufficient requested CPU or memory.
- Taints without matching tolerations.
- Node selector or required node affinity cannot be satisfied.
- Required pod affinity/anti-affinity cannot be satisfied.
- Topology spread constraints cannot be met.
- PVC is not bound or volume topology prevents placement.
- Node is cordoned or otherwise unavailable.

Always inspect the Pod's Events and scheduling conditions before guessing.

## 6. Senior-level operational questions

**What happens if the API server is unavailable?** New API operations, scheduling decisions, controller reconciliation, and status updates are impaired. Existing containers may continue running on nodes, but control-plane-driven changes and recovery are limited. The exact behavior depends on the failure and component state.

**What happens if etcd loses quorum?** The cluster cannot safely commit new etcd writes. API operations requiring persistence fail or become unavailable. Restore quorum or recover from a tested backup using the supported procedure; do not manually edit etcd data.

**Does kubectl apply mean the workload is live?** No. It means the API request was accepted. Check rollout status, Pod conditions, endpoints, and application-level health.

**Why can a resource exist but not work?** API object creation is separate from downstream reconciliation, scheduling, cloud provisioning, network programming, volume attachment, and application readiness.

## 7. Useful commands

```bash
kubectl cluster-info
kubectl get nodes -o wide
kubectl get --raw='/readyz?verbose'
kubectl get --raw='/livez?verbose'
kubectl get events -A --sort-by=.lastTimestamp
kubectl get pods -A -o wide
kubectl describe pod <pod> -n <namespace>
kubectl get deploy,rs,pods -n <namespace>
kubectl explain deployment.spec --recursive
```

For managed control planes such as EKS, access to control-plane host processes and etcd is intentionally abstracted. Use the cloud provider's control-plane health, audit, and logging facilities alongside Kubernetes API evidence.
