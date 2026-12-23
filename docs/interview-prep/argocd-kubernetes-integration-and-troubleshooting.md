# Argo CD integration with Kubernetes: architecture, deployment and troubleshooting

Argo CD is a declarative GitOps continuous-delivery controller for Kubernetes. It continuously compares the desired state stored in Git (or another supported source) with the live state in a target cluster, reports drift and can reconcile the cluster according to an application's sync policy.

This guide covers a production-oriented integration, a practical deployment flow, common failure modes and interview-level troubleshooting. Examples use Helm installation and a Kubernetes application manifest. Adapt versions, domains, credentials and policies to your environment; do not copy example secrets into production.

## 1. GitOps operating model

The core rule is: **Git is the source of truth for the desired state; Argo CD is the reconciler.**

A typical flow:

1. A developer changes application code or Kubernetes configuration.
2. CI builds, tests, scans and publishes an immutable container image.
3. CI updates the image reference in a GitOps repository (or publishes a versioned Helm chart).
4. A pull request is reviewed and merged.
5. Argo CD detects the desired-state change.
6. The repo-server fetches the source and renders manifests (Helm, Kustomize, Jsonnet or plain YAML).
7. The application controller compares rendered desired resources with live cluster resources.
8. Argo CD reports OutOfSync/Healthy state and, when configured, synchronizes the changes.
9. Kubernetes controllers schedule Pods, pull images and converge the workload.

CI should generally build and publish artifacts, not run `kubectl apply` against production. This separates artifact creation from environment promotion and leaves a reviewable Git history.

```mermaid
flowchart LR
  DEV[Developer] --> PR[Application or GitOps PR]
  PR --> CI[CI: test, scan, build]
  CI --> REG[Container registry]
  CI --> GIT[GitOps repository: image tag and manifests]
  GIT --> RS[Argo CD repo-server: fetch and render]
  RS --> AC[Argo CD application controller]
  AC --> CMP[Compare desired and live state]
  CMP -->|sync when allowed| API[Kubernetes API server]
  API --> CTRL[Kubernetes controllers and scheduler]
  CTRL --> POD[Running application Pods]
  AC --> STATUS[Sync and health status]
```

## 2. Argo CD architecture and component responsibilities

| Component | Responsibility | Operational concern |
|---|---|---|
| argocd-server | API/UI, authentication integration and application-facing API | Ingress/TLS, SSO, RBAC and availability |
| argocd-repo-server | Clones/fetches repositories and renders manifests | Git reachability, credentials, CPU/memory, plugin/tool versions and cache |
| application-controller | Watches Applications, compares desired/live state and performs sync operations | Cluster API access, reconciliation load, sharding and controller health |
| Redis | Caching and supporting Argo CD state | Availability and memory; follow supported HA architecture |
| ApplicationSet controller | Generates Application resources from generators/templates | Generator permissions, template correctness and generated app ownership |
| Dex (if enabled) | OIDC/SSO integration in configurations that use Dex | Identity provider configuration and callback URLs |
| Notifications controller (optional) | Sends sync/health notifications | Webhook credentials and delivery failures |

The control plane components are normally installed in a dedicated namespace such as `argocd`. The destination application resources are deployed into application namespaces.

## 3. Integration patterns

### Pattern A: Argo CD runs inside the destination cluster

This is the simplest starting point:
- Install Argo CD in the cluster.
- Register the Git repository.
- Create an Application pointing to a repository path and destination namespace.
- Argo CD uses its in-cluster service account to communicate with the Kubernetes API.

Advantages: no separate cluster credential to maintain for the local cluster. Trade-off: the GitOps control plane shares a failure domain with the workloads it manages.

### Pattern B: Central Argo CD manages multiple clusters

A platform team operates one or more Argo CD instances and registers remote clusters.

Design carefully:
- Give Argo CD least-privilege access to each destination cluster.
- Protect and rotate cluster credentials; prefer supported short-lived identity mechanisms where available.
- Restrict which Projects can deploy to which clusters/namespaces.
- Consider network connectivity, private API endpoints, DNS, firewall/security-group rules and certificate trust.
- Plan for control-plane failure: remote workloads continue running, but reconciliation and new deployments pause.
- Consider regional or tenant isolation requirements before choosing one central instance for every cluster.

Do not assume a single central Argo CD is always the best answer. Separate instances may be appropriate for security, scale, blast-radius or regulatory boundaries.

## 4. Install Argo CD into Kubernetes

### Prerequisites

- A working Kubernetes cluster and an administrative context for initial installation.
- `kubectl` and Helm installed locally or in a controlled platform pipeline.
- A dedicated namespace and an approved Argo CD release version.
- Git repository access from repo-server.
- Network and DNS access to the Kubernetes API and Git provider.
- A plan for TLS, SSO, RBAC, backups and upgrades before production exposure.

### Install using the official Helm chart

Add the chart repository and inspect available versions before selecting and pinning a tested release:

```bash
helm repo add argo https://argoproj.github.io/argo-helm
helm repo update

kubectl create namespace argocd

helm search repo argo/argo-cd --versions | head
helm show values argo/argo-cd --version <tested-chart-version> > values-reference.yaml

helm upgrade --install argocd argo/argo-cd \
  --namespace argocd \
  --version <tested-chart-version> \
  --values values-production.yaml \
  --wait
```

Use a reviewed `values-production.yaml` stored in platform configuration. Pin the chart and image versions; do not blindly use the latest chart in production. For HA, ingress, metrics, network policies, resource requests/limits and persistence, follow the chart's values reference and Argo CD's supported HA guidance.

Verify the installation:

```bash
kubectl get pods -n argocd
kubectl get svc -n argocd
kubectl get deployments,statefulsets -n argocd
kubectl get events -n argocd --sort-by=.lastTimestamp
```

All expected components should be Ready. Investigate CrashLoopBackOff, Pending, ImagePullBackOff and failed probes before proceeding.

### Access the UI for an initial lab

For a temporary, local-only lab:

```bash
kubectl port-forward svc/argocd-server -n argocd 8080:443
```

Open `https://localhost:8080`. For a first-time installation, retrieve the initial admin password if that account is enabled by the selected installation method:

```bash
argocd admin initial-password -n argocd
# Or inspect the documented initial secret for your installation.
```

Change/disable the initial admin credential according to the security baseline. Do not expose the UI publicly without TLS, strong authentication, RBAC and network restrictions. For production, configure an approved Ingress/Gateway or load balancer and SSO.

## 5. Connect a Git repository

Argo CD must be able to read the source repository. Prefer a dedicated read-only deploy key, GitHub App or supported credential mechanism over a personal access token.

For a private repository, the CLI can register credentials interactively:

```bash
argocd repo add https://github.com/<org>/<gitops-repo>.git \
  --username <git-user-or-token-username> \
  --password <scoped-token>
```

For SSH, add the repository using an approved deploy key and verify the host key. Avoid placing credentials in shell history, plain-text manifests or Git. Use an external secret manager or sealed/secret-management workflow for credential lifecycle.

Check repository connectivity and status:

```bash
argocd repo list
argocd repo get https://github.com/<org>/<gitops-repo>.git
```

Repo-server must be able to resolve and reach the Git host. For private networking, check DNS, proxy configuration, egress policy, firewall rules and TLS trust.

## 6. Create a minimal Application

Example repository structure:

```text
gitops-repo/
├── apps/
│   └── payments/
│       └── application.yaml
└── services/
    └── payments/
        ├── deployment.yaml
        ├── service.yaml
        └── kustomization.yaml
```

Example Argo CD Application (save as `apps/payments/application.yaml`):

```yaml
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: payments
  namespace: argocd
spec:
  project: payments
  source:
    repoURL: https://github.com/<org>/<gitops-repo>.git
    targetRevision: main
    path: services/payments
  destination:
    server: https://kubernetes.default.svc
    namespace: payments
  syncPolicy:
    automated:
      prune: false
      selfHeal: true
    syncOptions:
      - CreateNamespace=true
```

Apply the Application bootstrap object once:

```bash
kubectl apply -f apps/payments/application.yaml
argocd app get payments
argocd app diff payments
argocd app sync payments
argocd app wait payments --health --sync --timeout 300
```

The example enables automated self-healing but deliberately leaves pruning disabled. In a real environment, decide explicitly whether automated pruning is safe. A typo or accidental deletion in Git can otherwise delete live resources. Protect stateful resources and use resource finalizers and backup/restore practices appropriately.

For the local cluster, `https://kubernetes.default.svc` is the standard in-cluster destination server. For a registered remote cluster, use the destination name or server URL registered with Argo CD.

## 7. AppProject: enforce deployment boundaries

An AppProject constrains the sources, destinations and resource kinds an Application may use. Do not leave every team application in the permissive default project.

```yaml
apiVersion: argoproj.io/v1alpha1
kind: AppProject
metadata:
  name: payments
  namespace: argocd
spec:
  description: Payments team workloads
  sourceRepos:
    - https://github.com/<org>/<gitops-repo>.git
  destinations:
    - namespace: payments
      server: https://kubernetes.default.svc
  namespaceResourceWhitelist:
    - group: "*"
      kind: "*"
  clusterResourceWhitelist: []
```

Tighten the resource allow-list to only what the team needs. Cluster-scoped resources (for example CRDs, ClusterRoles and StorageClasses) should generally be owned by a platform project with explicit review, rather than granted to every application team.

Also configure Argo CD RBAC so teams can manage only their Projects/Applications and cannot change platform-level settings.

## 8. Sync behavior and deployment strategies

| Feature | Behavior | Caution |
|---|---|---|
| Manual sync | Operator reviews diff and starts reconciliation | Human action required |
| Automated sync | Controller syncs when desired state differs | Requires safe promotion and guardrails |
| Self-heal | Reverts live drift back to Git | Manual hotfixes may be overwritten |
| Prune | Deletes live resources removed from desired state | Can cause destructive deletion |
| CreateNamespace | Creates destination namespace if missing | Namespace ownership and labels need planning |
| Sync waves | Orders resources using wave annotations | Ordering is not a substitute for readiness or dependency design |
| Hooks | Runs PreSync, Sync or PostSync jobs | Hook cleanup, retries and idempotency matter |
| Rollback | Reverts to a prior desired revision through supported workflows | Git revert is usually the auditable GitOps correction |

Argo CD is not itself a progressive-delivery engine equivalent to every canary/blue-green controller. For advanced traffic shifting and metric-driven promotion, integrate a suitable rollout controller (for example Argo Rollouts) and service-mesh/ingress capabilities.

### Sync waves example

```yaml
metadata:
  annotations:
    argocd.argoproj.io/sync-wave: "-1"
```

Lower-numbered waves are applied before higher-numbered waves. Use health checks and hooks carefully; a wave can stall if an earlier resource never becomes healthy.

## 9. Common deployment issues and how to fix them

### 9.1 Application is OutOfSync

**Symptoms:** Argo CD reports OutOfSync although the last sync appeared successful.

**Likely causes**
- Someone changed the live object manually.
- A mutating admission webhook or another controller modifies fields.
- Defaulted fields or generated fields differ between rendered and live resources.
- Helm/Kustomize output changed due to tool/version differences.
- A source revision moved or the desired path changed.

**Fix**
1. Run `argocd app diff <app>` and inspect the exact resource/field.
2. Compare rendered manifests with the live object: `argocd app manifests <app>` and `kubectl get <kind> <name> -n <ns> -o yaml`.
3. Identify the owner of the field; do not blindly ignore differences.
4. Correct the Git source or configure narrowly scoped `ignoreDifferences` for fields intentionally owned by another controller.
5. Use self-heal only when Git should be authoritative for that field.

### 9.2 Sync fails with permission denied / forbidden

**Symptoms:** `forbidden`, `cannot patch resource`, or sync operation fails on a resource.

**Likely causes**
- Destination cluster credential or service account lacks RBAC.
- AppProject denies the destination, source repository or resource kind.
- A cluster-scoped resource is blocked by project policy.
- Argo CD controller has insufficient permissions for a required API group.

**Fix**
- Inspect the sync operation details and controller logs.
- Check the AppProject source/destination/resource allow-lists.
- Verify the destination cluster registration and the identity used by Argo CD.
- Grant least-privilege RBAC for only the required resources and namespaces.
- Do not solve this by granting cluster-admin to every application.

### 9.3 Repository authentication or connection failure

**Symptoms:** `repository not found`, authentication failed, SSH host-key error, timeout or TLS certificate error.

**Likely causes**
- Wrong URL, token, deploy key or expired credential.
- Repo-server cannot reach the Git provider.
- SSH host key is missing/untrusted.
- Corporate proxy, DNS, firewall or custom CA is not configured.

**Fix**
- Check `argocd repo list` and repository connection status.
- Test DNS and TCP/TLS reachability from the repo-server Pod.
- Rotate credentials and use a scoped read-only identity.
- Configure the approved proxy and CA bundle; verify the repository URL and SSH known-host entry.
- Inspect repo-server logs; never paste credentials into logs or tickets.

### 9.4 Comparison/rendering fails

**Symptoms:** `Manifest generation error`, `failed to load target state`, Helm/Kustomize plugin error.

**Likely causes**
- Invalid YAML or malformed chart values.
- Incorrect source path, chart name or target revision.
- Missing Helm/Kustomize/plugin binary or unsupported version.
- Helm dependency not fetched or private chart registry authentication missing.
- Config Management Plugin failure.

**Fix**
- Validate manifests in CI with the same tool versions as repo-server.
- Run `helm template` or `kustomize build` locally against the exact revision.
- Verify `spec.source.path`, chart, values files and targetRevision.
- Pin and align rendering tool versions; configure repository/OCI credentials.
- Inspect repo-server logs and plugin sidecar logs if used.

### 9.5 Application is Synced but Progressing / Degraded

**Symptoms:** Sync status is Synced, but health is Progressing or Degraded.

**Meaning:** Desired manifests were applied; the workload has not reached the expected health state. Sync success does not mean the application is healthy.

**Fix**
```bash
kubectl get deploy,rs,pods -n <namespace>
kubectl describe pod <pod> -n <namespace>
kubectl get events -n <namespace> --sort-by=.lastTimestamp
kubectl logs <pod> -n <namespace> --all-containers
```

Then check:
- ImagePullBackOff: image name/tag, registry auth, node egress and image architecture.
- CrashLoopBackOff: container logs, command/args, configuration, secrets, probes and resource limits.
- Pending: requests vs capacity, taints/tolerations, affinity/topology constraints, PVC binding and quota.
- Readiness failures: probe path/port, startup time, dependencies and application health.
- PVC Pending: StorageClass, CSI driver, access mode, topology and quota.

### 9.6 Sync is stuck or resources remain progressing

**Likely causes**
- A hook Job never completes.
- A CRD is not established before its custom resources are applied.
- Sync waves wait on a resource whose health never becomes Healthy.
- A resource is blocked by admission policy or API discovery.
- A controller responsible for reconciliation is unhealthy.

**Fix**
- Inspect the operation details and events for the exact resource.
- Check hook Job logs and cleanup policy.
- Put CRDs and dependent custom resources in correct waves or separate bootstrap applications.
- Verify the CRD is Established and its controller/webhook is Ready.
- Check admission webhook service endpoints, certificates and API server reachability.
- Do not repeatedly retry a destructive or non-idempotent hook without understanding its effects.

### 9.7 Prune deletes or threatens an unexpected resource

**Likely causes**
- A resource was removed/renamed in Git.
- Application tracking/ownership changed.
- Multiple Applications manage the same resource.
- Prune was enabled without reviewing the diff.

**Fix**
- Pause automated sync if necessary and inspect the diff and operation history.
- Identify the owning Application and tracking metadata.
- Avoid overlapping ownership; establish one source of truth per resource.
- Use `Prune=false` or `Delete=false` annotations where justified, and document lifecycle ownership.
- Protect stateful data with backups and independent retention policies. Do not assume a PVC or cloud disk is safe merely because the workload is GitOps-managed.

### 9.8 ApplicationSet does not generate Applications

**Likely causes**
- Generator cannot access the Git/cluster/SCM source.
- Generator configuration or template is invalid.
- AppProject/cluster destination constraints reject generated Applications.
- ApplicationSet controller is unhealthy or lacks permissions.

**Fix**
- Inspect ApplicationSet status and controller logs.
- Validate generator inputs, repository credentials, labels and template substitutions.
- Confirm generated Application objects and their Project/destination policy.
- Check controller RBAC and source API rate limits.

### 9.9 Remote cluster is Unknown or unreachable

**Likely causes**
- Kubernetes API endpoint is private and not reachable from Argo CD.
- Cluster credential expired or was rotated.
- DNS, security groups, firewall, proxy or CA trust is wrong.
- API server is overloaded or cluster registration is stale.

**Fix**
- Check `argocd cluster list` and cluster details.
- Verify network path from Argo CD to the remote API endpoint.
- Validate credentials, certificate authority and identity permissions.
- Confirm API server health and audit logs.
- Use supported short-lived identity/credential integration where possible and rotate credentials safely.

### 9.10 Argo CD is slow or overloaded

**Symptoms:** delayed refresh, long sync queues, repo-server timeouts, high CPU/memory, controller restarts.

**Likely causes**
- Too many Applications or resources for the configured replica/worker capacity.
- Large repositories/charts or expensive manifest generation.
- Git/API rate limiting or slow network.
- Excessive polling, refresh churn or repeated health checks.
- Controller/repo-server resources too small or poor sharding strategy.

**Fix**
- Measure component CPU, memory, restarts, request latency and queue/reconciliation behavior.
- Scale repo-server/controller using supported settings and test the effect.
- Use repository layout and ApplicationSet patterns that avoid unnecessary duplication.
- Tune reconciliation and cache settings only after measurement.
- Consider controller sharding and multiple Argo CD instances for meaningful tenancy or scale boundaries.
- Set resource requests/limits and alerts; load-test before large fleet onboarding.

### 9.11 Admission webhook or policy rejects deployment

**Symptoms:** sync reports an admission error, policy violation or webhook timeout.

**Likely causes**
- Invalid security context, image policy, resource request or required labels.
- Webhook service unavailable or certificate expired.
- Policy differs between environments.

**Fix**
- Read the full Kubernetes API error and identify the rejecting webhook/policy.
- Check webhook Pods, Service endpoints, certificates and API server connectivity.
- Fix the manifest to meet policy; do not disable admission controls as a routine workaround.
- Validate policies in CI before merge.

### 9.12 Two Applications fight over the same resource

**Symptoms:** repeated OutOfSync/self-heal loops or one app overwrites another's changes.

**Likely causes**
- Overlapping directory paths or Helm releases.
- Shared cluster-scoped resource is declared by multiple apps.
- Parent and child Application definitions both attempt to own the same resource.

**Fix**
- Define explicit ownership boundaries and one authoritative Application per resource.
- Split shared platform components into a platform-owned Application.
- Review App-of-Apps and ApplicationSet templates for path overlap.
- Use resource tracking labels/annotations consistently.

## 10. A repeatable troubleshooting command set

```bash
# Application summary, diff and operation history
argocd app get <app>
argocd app diff <app>
argocd app history <app>
argocd app logs <app>

# Repository and destination cluster connectivity
argocd repo list
argocd cluster list

# Argo CD control-plane health
kubectl get pods -n argocd -o wide
kubectl get events -n argocd --sort-by=.lastTimestamp
kubectl logs deploy/argocd-application-controller -n argocd
kubectl logs deploy/argocd-repo-server -n argocd
kubectl logs deploy/argocd-server -n argocd

# Workload health in the destination namespace
kubectl get deploy,rs,pods,svc,endpointslice -n <namespace>
kubectl describe pod <pod> -n <namespace>
kubectl get events -n <namespace> --sort-by=.lastTimestamp
```

Controller deployment names may differ by chart/version and HA configuration. Use `kubectl get pods,deploy,statefulsets -n argocd` to discover the actual names.

## 11. Production design and security checklist

### Source and supply chain
- Use protected branches, required reviews, CODEOWNERS and signed/verified commits where appropriate.
- Pin image digests or immutable tags; do not deploy mutable `latest`.
- Scan images and manifests; record provenance and promote the same artifact across environments.
- Separate application source from environment configuration when that improves ownership and promotion controls.

### Access and tenancy
- Use SSO/OIDC and least-privilege Argo CD RBAC.
- Use AppProjects to restrict repositories, destination clusters/namespaces and resource kinds.
- Keep cluster-admin and platform configuration ownership restricted.
- Use read-only Git credentials and rotate them.
- Avoid storing plaintext secrets in Git. Use an approved external secret manager or encryption workflow.

### Reliability
- Use supported HA deployment guidance for production.
- Monitor API server, controller, repo-server, Redis and ApplicationSet controller health.
- Back up Argo CD configuration, Projects, Applications, repository/cluster configuration and the Git source of truth. Protect secrets separately and test restoration.
- Define recovery: if Argo CD is unavailable, existing Kubernetes workloads normally continue running; GitOps reconciliation and new changes pause until the control plane returns.
- Test upgrades in a representative environment and pin chart/application versions.
- Define rollback as a reviewed Git revert or promotion of a known-good revision. Avoid ad-hoc live edits that leave Git inconsistent.

### Metrics and alerting
Monitor at least:
- Argo CD component availability and restarts.
- Applications OutOfSync, Degraded or Unknown beyond an agreed duration.
- Sync failures and time-to-sync.
- Repo-server manifest-generation errors and latency.
- Controller reconciliation backlog/latency and API throttling.
- Git provider failures and remote cluster connectivity.

Use the metrics exposed by the deployed Argo CD version and chart; metric names and labels can change across releases. Validate dashboards against the actual version.

## 12. Interview-level scenarios

### Scenario A: Argo CD says Synced, but users see the old application version

Discuss:
- Is the image tag immutable and did CI update the GitOps repository?
- Did Argo CD render the expected image reference?
- Did the Deployment rollout complete and are old Pods still receiving traffic?
- Did image pull fail, or is the application cache/CDN serving stale content?
- Is the Service selecting the new and old ReplicaSets as expected?
- Verify rollout history, Pod image IDs and traffic routing.

### Scenario B: Application is OutOfSync immediately after every sync

Discuss:
- Identify the exact field in `argocd app diff`.
- Determine whether another controller/webhook owns that field.
- Check multiple Application ownership and tracking metadata.
- Add a narrow ignore-difference only when ownership is intentional and documented.

### Scenario C: Argo CD cannot deploy to a private EKS cluster

Discuss:
- Where does Argo CD run and can it resolve/reach the private EKS API endpoint?
- Are VPC routes, peering/TGW, DNS, security groups and NACLs correct?
- Is the cluster registered with a valid identity and CA?
- Does the identity map to Kubernetes RBAC permissions?
- Does AppProject allow the destination?

### Scenario D: A production sync deletes a resource

Discuss:
- Was prune enabled? Was the resource removed or renamed in Git?
- Is it managed by another Application or controller?
- Pause further destructive reconciliation, assess impact and restore through the authoritative source.
- Restore data from backup if necessary; a Git revert cannot restore deleted persistent data.
- Add review, policy and lifecycle safeguards.

### Scenario E: How do you design GitOps for 100 teams and many clusters?

A strong answer should cover:
- Team and environment boundaries, AppProjects and RBAC.
- ApplicationSet generators and standardized templates.
- Repository strategy and ownership boundaries.
- Central vs federated Argo CD instances based on scale, blast radius and trust.
- Controller sharding, repo-server capacity, API rate limits and metrics.
- Promotion, approvals, drift policy, secrets, audit and disaster recovery.

## 13. Key references

- [Argo CD documentation](https://argo-cd.readthedocs.io/en/stable/)
- [Argo CD getting started](https://argo-cd.readthedocs.io/en/stable/getting_started/)
- [Argo CD declarative setup](https://argo-cd.readthedocs.io/en/stable/operator-manual/declarative-setup/)
- [Argo CD Application specification](https://argo-cd.readthedocs.io/en/stable/user-guide/application-specification/)
- [Argo CD Projects](https://argo-cd.readthedocs.io/en/stable/user-guide/projects/)
- [Argo CD automated sync](https://argo-cd.readthedocs.io/en/stable/user-guide/auto_sync/)
- [Argo CD high availability](https://argo-cd.readthedocs.io/en/stable/operator-manual/high_availability/)
- [Argo Helm chart](https://github.com/argoproj/argo-helm/tree/main/charts/argo-cd)
- [Kubernetes deployments](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/)
