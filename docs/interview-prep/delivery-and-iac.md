# CI/CD, GitOps and infrastructure as code

## Secure delivery pipeline

```mermaid
flowchart LR
  DEV[Commit / pull request] --> TEST[Unit / integration / policy tests]
  TEST --> BUILD[Build immutable artifact]
  BUILD --> SCAN[Dependency / image / IaC scans]
  SCAN --> SIGN[Provenance / signing / SBOM]
  SIGN --> STAGE[Deploy staging]
  STAGE --> VERIFY[Smoke / contract / SLO checks]
  VERIFY --> CANARY[Progressive production rollout]
  CANARY --> GATE{Healthy?}
  GATE -- yes --> PROMOTE[Promote]
  GATE -- no --> ROLLBACK[Stop / rollback / mitigate]
```

## Pipeline principles

- Build once and promote the same immutable artifact.
- Separate build identity from deployment identity; apply least privilege.
- Keep secrets out of source, logs and artifacts.
- Pin dependencies/actions where feasible and protect release environments.
- Generate SBOM and provenance; verify artifacts at deploy time.
- Validate Terraform plans and Kubernetes manifests before approval.
- Use smoke tests and user-impact/SLO gates after rollout.
- Keep rollback/forward-fix procedures tested and observable.

## Deployment strategies

| Strategy | Strength | Risk |
|---|---|---|
| Rolling | Resource efficient | Mixed versions; capacity and compatibility |
| Blue/green | Fast traffic switch and rollback | Duplicate capacity; state/schema compatibility |
| Canary | Limits initial blast radius | Needs representative traffic and trustworthy metrics |
| Feature flag | Decouples deploy from release | Flag debt and configuration risk |

Use expand-migrate-contract for database schema changes so old and new application versions can coexist.

## GitOps reconciliation

```mermaid
flowchart LR
  G[Git desired state] --> CTRL[Argo CD / GitOps controller]
  LIVE[Cluster live state] --> CTRL
  CTRL --> DIFF[Diff / drift detection]
  DIFF -->|policy| SYNC[Apply manifests]
  SYNC --> LIVE
  LIVE --> STATUS[Health / sync status]
```

GitOps controllers compare desired and live state. Clarify repo separation, promotion strategy, secret handling, sync waves, health checks, pruning, drift policy and emergency changes. Reconciliation is not automatically a safe rollback strategy.

## Terraform and CloudFormation

Terraform: state maps configuration to managed objects; protect remote state with encryption, access control and locking. Review plans; understand refresh, drift, import, lifecycle and dependency graph. Use small composable modules. Avoid concurrent state mutation and broad destructive applies.

CloudFormation: understand stacks, change sets, rollback, drift detection, nested stacks and stack policies. Plan replacement behavior for stateful resources and set deletion/update policies deliberately.

## Recovery question

A pipeline applies a bad infrastructure change. Stop further rollout, identify affected resources and state, compare intended/actual change, restore service using the safest known path, then reconcile IaC so manual recovery is not overwritten. Validate dependencies and document why review/test gates failed.
