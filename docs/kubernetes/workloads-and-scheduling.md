# Workloads, scheduling, and resource management

## 1. Workload controllers

| Resource | Intended use | Important behavior |
|---|---|---|
| Pod | Smallest deployable Kubernetes unit | One or more tightly coupled containers sharing network namespace and optional volumes |
| Deployment | Stateless or replaceable workloads | Manages ReplicaSets and rollout history |
| ReplicaSet | Maintains a desired number of matching Pods | Usually managed by a Deployment |
| StatefulSet | Stateful workloads needing stable identity | Stable ordinal identity and volume-claim association; ordered behavior configurable |
| DaemonSet | Node-level agents | Ensures a Pod on each eligible node |
| Job | Finite task | Runs Pods to completion with retry/completion semantics |
| CronJob | Scheduled finite task | Creates Jobs on a schedule; concurrency and missed-start behavior need configuration |

Use Deployments for replaceable stateless replicas. Use StatefulSets when stable identity and storage association matter; StatefulSet does not make an application distributed or highly available by itself.

## 2. Pod lifecycle and conditions

A Pod's phase is a coarse summary, not a complete health signal. Inspect conditions and container states.

- Pending: accepted but not yet fully scheduled/setup/running.
- Running: bound to a node and at least one container is running or starting.
- Succeeded: all containers completed successfully.
- Failed: all containers terminated and at least one failed.
- Unknown: the control plane cannot determine Pod state, often due to node communication loss.

Container states include Waiting, Running, and Terminated. Reasons such as CrashLoopBackOff, ImagePullBackOff, and OOMKilled provide clues; they are not Pod phases.

## 3. Scheduling constraints

The scheduler considers resource requests and hard placement constraints before scoring feasible nodes.

### Node selector and node affinity

- nodeSelector is a simple hard label match.
- requiredDuringSchedulingIgnoredDuringExecution is a hard node-affinity constraint.
- preferredDuringSchedulingIgnoredDuringExecution is a scoring preference.
- IgnoredDuringExecution means a later label change does not automatically evict the already-running Pod.

### Taints and tolerations

A taint repels Pods from a node unless the Pod has a matching toleration. A toleration permits scheduling; it does not force a Pod onto the node.

Common effects:
- NoSchedule: scheduler will not place non-tolerating Pods there.
- PreferNoSchedule: soft preference to avoid the node.
- NoExecute: can evict running non-tolerating Pods; tolerationSeconds can delay eviction.

### Pod affinity and anti-affinity

Affinity can co-locate Pods; anti-affinity can separate them. Required rules are hard constraints and can reduce schedulable capacity. Use topology keys carefully and consider the cost of highly constrained placement.

### Topology spread constraints

Spread workloads across failure domains such as zones or nodes using topologySpreadConstraints. Consider maxSkew, topologyKey, whenUnsatisfiable, selectors, and eligible domains. A strict spread policy can leave Pods Pending when the cluster lacks balanced capacity.

## 4. Requests, limits, QoS, and eviction

- CPU request: scheduler placement input and CPU shares/weight under contention; CPU usage can exceed the request when capacity is available.
- CPU limit: enforced as a ceiling through throttling; overly tight limits can cause latency and throttling.
- Memory request: scheduler placement input and an input to eviction/QoS behavior.
- Memory limit: exceeding the container memory limit can result in an OOM kill.
- Ephemeral storage: requests and limits can be specified; node disk pressure can trigger eviction.

QoS classes:
- Guaranteed: every container has CPU and memory requests equal to limits, with the required values set.
- Burstable: at least one request/limit is set, but the Pod does not meet Guaranteed criteria.
- BestEffort: no CPU or memory requests/limits are specified.

QoS is relevant to eviction preference under node pressure, but actual eviction behavior also considers usage relative to requests and other signals. Do not assume QoS alone predicts every eviction.

## 5. Probes

| Probe | Meaning | Failure action |
|---|---|---|
| Startup | Has the application completed startup? | Container is restarted after configured failure threshold |
| Readiness | Should this container receive Service traffic? | Container is marked not ready; traffic endpoints are updated |
| Liveness | Is this container stuck and should it be restarted? | Container is restarted after configured failure threshold |

Guidance:
- Use startup probes for slow-starting applications so liveness does not fire prematurely.
- Readiness should reflect whether the instance can safely serve requests.
- Liveness should detect a condition that a restart can plausibly fix.
- Avoid making liveness depend on every downstream service. A shared dependency outage can otherwise create a restart storm.
- Tune initial delay, period, timeout, and thresholds based on measured application behavior.

## 6. Rollouts and disruption

A Deployment rolling update gradually replaces old Pods. maxSurge controls additional Pods above desired replicas; maxUnavailable controls how many replicas may be unavailable during the rollout.

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: api
spec:
  replicas: 3
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxUnavailable: 0
      maxSurge: 1
  selector:
    matchLabels:
      app: api
  template:
    metadata:
      labels:
        app: api
    spec:
      containers:
        - name: api
          image: nginx:1.27
          resources:
            requests:
              cpu: 100m
              memory: 128Mi
            limits:
              memory: 256Mi
          readinessProbe:
            httpGet:
              path: /
              port: 80
```

Useful commands:

```bash
kubectl rollout status deployment/api -n <namespace>
kubectl rollout history deployment/api -n <namespace>
kubectl rollout undo deployment/api -n <namespace>
kubectl set image deployment/api api=<image> -n <namespace>
```

A rollback restores a previous Pod template; it does not automatically reverse external database/schema changes or incompatible data migrations.

### PodDisruptionBudgets

A PDB limits voluntary disruptions (for example, some eviction-based maintenance flows). It does not prevent involuntary failures such as a node crash, and it does not guarantee application availability. A PDB that is too strict can block node drains. Validate replica count, readiness behavior, minAvailable/maxUnavailable, and maintenance capacity together.

## 7. Horizontal and vertical scaling

- HPA adjusts replica count based on configured metrics. CPU utilization calculations depend on resource requests.
- VPA recommends or applies resource sizing depending on mode and setup; applying changes may require Pod restarts.
- Cluster Autoscaler scales node groups based on unschedulable Pods and cloud node-group capacity.
- Karpenter provisions and consolidates nodes based on scheduling needs and its configured constraints.
- KEDA scales workloads using external/event-driven metrics and can support scale-to-zero patterns.

These mechanisms operate at different layers. HPA creates demand for Pods; node autoscaling provides node capacity for Pods that cannot be scheduled. Poor requests, restrictive affinity, quotas, PDBs, or cloud capacity limits can prevent scaling from resolving the issue.

## 8. Production diagnosis checklist

For a Pod that is not healthy:

1. kubectl get pod -o wide — phase, node, restart count, IP.
2. kubectl describe pod — conditions, Events, scheduling and probe failures.
3. kubectl logs and kubectl logs --previous — application output and previous crash.
4. Inspect requests/limits, probes, service account, volume mounts, image, and security context.
5. Check node conditions and allocatable capacity.
6. Check quota, affinity, taints, topology spread, PVC state, and admission denials.
7. Validate readiness and Service endpoints before declaring recovery.

## 9. Interview prompts

- A Pod is Pending although kubectl get nodes shows all nodes Ready. What do you inspect?
- How do requests and limits affect scheduling, throttling, and OOM?
- When would you use StatefulSet instead of Deployment?
- How can a PDB block a node upgrade?
- Why can a liveness probe create an incident during a downstream outage?
- How would you spread a critical service across availability zones without making it unschedulable?
