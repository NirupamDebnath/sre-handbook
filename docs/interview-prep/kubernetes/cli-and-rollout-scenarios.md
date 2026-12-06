# Kubernetes CLI and rollout troubleshooting

This chapter collects the command explanations and Deployment rollout scenario practised during interview preparation. Examples assume a context with permission to read the relevant resources.

## 1. Inspect cluster nodes

```bash
kubectl get nodes -o wide
```

- `kubectl`: Kubernetes command-line client.
- `get nodes`: list Node resources from the API server.
- `-o wide`: include additional columns such as internal/external IP, OS image, kernel version, container runtime, and kubelet version (the exact columns vary by Kubernetes version).

Use it for a quick inventory and first-pass node health check. `Ready` is a useful signal, not proof that every workload or node subsystem is healthy.

Useful follow-ups:

```bash
kubectl describe node <node-name>
kubectl get nodes --show-labels
kubectl get pods -A -o wide
```

In an interview, explain how you would correlate node readiness with conditions such as `MemoryPressure`, `DiskPressure`, `PIDPressure`, taints, kubelet health, and workload placement.

## 2. Inspect cluster events

```bash
kubectl get events -A --sort-by=.lastTimestamp
```

- `get events`: retrieve Event resources.
- `-A`: include all namespaces (`--all-namespaces`).
- `--sort-by=.lastTimestamp`: sort using the legacy Event `lastTimestamp` field when populated.

Events provide useful, time-bounded clues about scheduling, probes, image pulls, mounts, and node or controller actions. They are best-effort diagnostic records with limited retention, not a durable audit log or monitoring system. Depending on the Event API version and producer, `lastTimestamp` may be empty; sorting by `.metadata.creationTimestamp` is a useful alternative for creation order.

```bash
# Warning events only
kubectl get events -A --field-selector type=Warning

# Events in one namespace
kubectl get events -n production

# Watch new events
kubectl get events -A --watch

# Sort by object creation timestamp
kubectl get events -A --sort-by=.metadata.creationTimestamp

# Inspect the events associated with a Pod
kubectl describe pod <pod-name> -n <namespace>
```

Common reasons include:

| Reason | Typical investigation |
|---|---|
| `FailedScheduling` | CPU/memory requests, taints/tolerations, affinity, topology constraints, PVC binding, available nodes |
| `BackOff` / `CrashLoopBackOff` | Current and previous container logs, exit code, probes, configuration, dependencies |
| `Unhealthy` | Probe path/port, startup duration, application health endpoint |
| `FailedMount` | PVC/PV state, CSI driver, mount options, permissions, Secret/ConfigMap references |
| `FailedCreatePodSandBox` | Runtime, CNI plugin, IPAM capacity, node networking |

Do not assume an Event alone proves root cause. Correlate it with Pod/Node status, logs, metrics, controller conditions, and the timeline.

## 3. Inspect the Kubernetes API schema

```bash
kubectl explain deployment.spec --recursive
```

- `explain`: display API field documentation.
- `deployment`: the Deployment resource (apps/v1).
- `.spec`: ask for the Deployment specification.
- `--recursive`: include nested fields.

This is useful when authoring manifests or checking field names and types against the API schema served by the cluster. Output can vary with Kubernetes version and installed CRDs.

Useful focused lookups:

```bash
kubectl explain deployment
kubectl explain deployment.spec.replicas
kubectl explain deployment.spec.strategy
kubectl explain deployment.spec.template.spec.containers
kubectl explain deployment.spec.template.spec.containers.resources
kubectl explain deployment.spec.template.spec.containers.readinessProbe
kubectl explain deployment.spec --api-version=apps/v1
```

Distinguish these commands:

| Command | Purpose |
|---|---|
| `kubectl explain` | API schema and field documentation |
| `kubectl get` | Read live resource objects |
| `kubectl describe` | Human-oriented resource details and related Events |
| `kubectl apply --dry-run=server` | Ask the API server to validate without persisting |
| `kubectl diff` | Compare desired manifest with live configuration |

## 4. Deployment manifest exercise

Requirement: three replicas, CPU request 250m, memory request 256Mi, CPU limit 1 core, memory limit 512Mi, HTTP readiness/liveness probes, and a rolling update with `maxUnavailable: 0`.

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: payment-service
  namespace: production
  labels:
    app: payment-service
spec:
  replicas: 3
  selector:
    matchLabels:
      app: payment-service
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxUnavailable: 0
      maxSurge: 1
  template:
    metadata:
      labels:
        app: payment-service
    spec:
      containers:
        - name: payment-service
          image: payment-service:v1.0.0
          ports:
            - name: http
              containerPort: 8080
              protocol: TCP
          resources:
            requests:
              cpu: 250m
              memory: 256Mi
            limits:
              cpu: "1"
              memory: 512Mi
          readinessProbe:
            httpGet:
              path: /health/ready
              port: http
            periodSeconds: 10
            timeoutSeconds: 2
            failureThreshold: 3
          livenessProbe:
            httpGet:
              path: /health/live
              port: http
            periodSeconds: 20
            timeoutSeconds: 2
            failureThreshold: 3
```

Field placement matters:

| Field | Location |
|---|---|
| Replicas, selector, rollout strategy | `Deployment.spec` |
| Pod labels | `Deployment.spec.template.metadata.labels` |
| Pod-level configuration | `Deployment.spec.template.spec` |
| Container resources and probes | `Deployment.spec.template.spec.containers[]` |

Key concepts:

- **Requests** are used by the scheduler for placement and are the basis for resource reservation/accounting.
- **CPU limits** constrain CPU through throttling; **memory limits** can lead to an OOM kill when exceeded.
- **Readiness** controls whether a Pod is considered ready to receive Service traffic. A failed readiness probe does not itself restart the container.
- **Liveness** detects a container that should be restarted. Repeated failures beyond the configured threshold cause kubelet to restart it.
- **Startup probes** are useful when initialization is slow; while a startup probe has not succeeded, liveness and readiness probing are held back.

Validate before applying:

```bash
kubectl apply --dry-run=server -f payment-deployment.yaml
kubectl diff -f payment-deployment.yaml
kubectl apply -f payment-deployment.yaml
kubectl rollout status deployment/payment-service -n production
kubectl get pods -n production -l app=payment-service
```

## 5. Scenario: rolling update stalls because the new Pod is unhealthy

Assume the Deployment has three healthy old replicas and:

```yaml
strategy:
  type: RollingUpdate
  rollingUpdate:
    maxUnavailable: 0
    maxSurge: 1
```

### Expected behaviour

1. The Deployment controller creates a new Pod, allowing up to one surge Pod above the desired replica count.
2. The new Pod fails to become Ready (for example, because its startup or readiness checks fail).
3. With `maxUnavailable: 0`, the controller should not intentionally scale down the old ReplicaSet below the desired available replica count as part of the rollout.
4. The old healthy replicas normally remain serving while the new Pod is not available; the rollout waits for progress.

**Important nuance:** a liveness failure causes the container to be restarted, but liveness and readiness are separate signals. A Pod may briefly become Ready and later fail liveness. If the controller has already observed it as available and scaled down an old replica, do not assume the old replica is instantly recreated in every timing sequence. Inspect actual ReplicaSet and Pod state. `maxUnavailable: 0` is a rollout strategy constraint, not an absolute zero-downtime guarantee against application, node, dependency, or traffic failures.

### Investigation sequence

```bash
# Deployment and rollout state
kubectl get deployment payment-service -n production
kubectl rollout status deployment/payment-service -n production
kubectl describe deployment payment-service -n production

# Compare old and new Pods / ReplicaSets
kubectl get rs -n production -l app=payment-service
kubectl get pods -n production -l app=payment-service -o wide

# Inspect the failing Pod and recent events
kubectl describe pod <new-pod-name> -n production
kubectl get events -n production --sort-by=.metadata.creationTimestamp

# Current and previous container logs
kubectl logs <new-pod-name> -n production
kubectl logs <new-pod-name> -n production --previous

# Inspect rollout history
kubectl rollout history deployment/payment-service -n production
```

Investigate in layers:

1. **Deployment/ReplicaSet:** desired, updated, ready and available replica counts; conditions; rollout deadline.
2. **Pod/container:** restart count, last termination reason and exit code, image/configuration, volume mounts, scheduling and node conditions.
3. **Probe correctness:** path, port, scheme, timeout, thresholds and whether the endpoint accurately represents the intended health signal.
4. **Application:** startup time, logs, deadlocks, thread pools, connection pools and dependency failures.
5. **Resources/platform:** CPU throttling, memory pressure/OOM kills, node capacity, CNI and storage issues.
6. **Service impact:** EndpointSlice membership, request success rate, latency and saturation—not just Pod phase.

For a container that is restarting, `kubectl logs --previous` is often especially valuable. If the image has no diagnostic tools, use an approved ephemeral debug container rather than modifying a production image just to add utilities.

### Prevent recurrence and protect production

**Use probes for distinct purposes.** Readiness should answer “can this instance serve traffic now?” Liveness should answer “is this process irrecoverably stuck and should it be restarted?” Avoid making liveness depend on a remote database or downstream service by default; a shared dependency outage can otherwise trigger restart storms. Add a startup probe for slow initialization.

Example startup probe:

```yaml
startupProbe:
  httpGet:
    path: /health/startup
    port: http
  periodSeconds: 5
  failureThreshold: 30
```

This gives roughly 150 seconds of startup-probe failure budget (30 checks at five-second intervals), subject to probe execution and scheduling.

**Set a progress deadline:**

```yaml
spec:
  progressDeadlineSeconds: 600
```

When the Deployment does not make progress within this interval, it reports `ProgressDeadlineExceeded`. This surfaces a stalled rollout; it does **not** automatically roll back the Deployment.

**Gate promotion:** use CI/CD or GitOps checks to wait for rollout completion, then evaluate application-level health and SLO signals (error rate, latency, saturation). For critical services, use canary or blue/green delivery with automated analysis and an explicit promotion/abort decision.

### Recovery

If the new release is causing risk, mitigate first. A Deployment rollback restores the previous Pod template revision:

```bash
kubectl rollout history deployment/payment-service -n production
kubectl rollout undo deployment/payment-service -n production
kubectl rollout status deployment/payment-service -n production

kubectl get deployment payment-service -n production
kubectl get rs -n production -l app=payment-service
kubectl get pods -n production -l app=payment-service
```

Then verify user-facing success rate, latency, traffic distribution and dependency health. A Deployment rollback does not automatically restore arbitrary external state such as a changed ConfigMap, Secret, database schema, or external dependency. Ensure configuration and schema changes have compatible rollback plans.

## 6. Interview answer: explain the incident in two minutes

> First, I would establish whether this is an application health issue, a Kubernetes configuration issue, or an infrastructure issue.
>
> With `maxUnavailable: 0` and `maxSurge: 1`, Kubernetes can create one additional Pod without intentionally reducing the available old replicas as part of the rollout. If the new Pod is not becoming Ready, the rollout cannot safely progress and the old healthy replicas should normally remain available.
>
> I would inspect Deployment conditions and ReplicaSets, then Pod events, restart counts and current/previous container logs. I would validate the probe endpoint and startup behaviour, and check resource pressure, configuration, storage, networking and downstream dependencies.
>
> For prevention, I would give startup, readiness and liveness probes distinct semantics, configure an appropriate progress deadline, and add release gates based on rollout status and application SLOs. For critical services I would use progressive delivery and automated canary analysis.
>
> If production is at risk, I would roll back to the last known-good Deployment revision, verify service-level recovery, and then address the root cause and improve the release safeguards.

## 7. Rapid-fire interview checks

| Question | Answer |
|---|---|
| Does a failed readiness probe restart a container? | No. It marks the Pod not Ready and affects traffic eligibility. |
| Does a failed liveness probe restart a container? | Yes, after the configured failure threshold. |
| Does `ProgressDeadlineExceeded` automatically roll back? | No. It reports that the Deployment failed to make progress. |
| Does `maxUnavailable: 0` guarantee zero downtime? | No. It constrains rollout-driven unavailability, not every failure mode. |
| Does Deployment rollback restore a ConfigMap or Secret changed separately? | Not necessarily. It rolls back the Pod template revision, not arbitrary external resources. |
| What is the first log command for a restarting container? | `kubectl logs <pod> --previous -n <namespace>`. |

## 8. Practice prompts

1. A node shows `NotReady`. Which node conditions, kubelet signals and events do you inspect?
2. Events show repeated `FailedScheduling`. How do you distinguish insufficient CPU/memory from taints, affinity, topology constraints and PVC binding?
3. A Pod is Running but not Ready. What does that tell you—and what does it not tell you?
4. A rollout reports `ProgressDeadlineExceeded`. What evidence do you collect before deciding whether to roll back?
5. A database outage causes many Pods to fail liveness checks. How would you prevent a restart storm and cascading failure?

**Practice rule:** explain the command or mechanism, state what evidence it provides, and name at least one limitation before jumping to a root-cause conclusion.
