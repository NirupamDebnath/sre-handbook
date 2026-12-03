# Kubernetes security

## 1. Security layers

Kubernetes security is layered. A secure platform needs identity, authorization, admission controls, workload hardening, network controls, supply-chain controls, secrets management, and auditability.

## 2. Authentication, authorization, and admission

**Authentication** answers: who is making the request? Kubernetes commonly integrates client certificates, bearer tokens, and external identity providers.

**Authorization** answers: may this identity perform this verb on this resource? RBAC is the usual built-in authorization mechanism.

**Admission** runs after authentication and authorization but before persistence. Mutating admission can change an object; validating admission can reject it. Admission policies/webhooks can enforce platform standards.

Do not confuse authentication, authorization, and admission: each protects a different stage.

## 3. RBAC

RBAC building blocks:
- Role: permissions within one namespace.
- ClusterRole: cluster-scoped permissions or reusable rules that may be bound in namespaces.
- RoleBinding: grants a Role or ClusterRole within a namespace.
- ClusterRoleBinding: grants a ClusterRole cluster-wide.

Principles:
- Least privilege; avoid wildcard verbs/resources.
- Separate human, automation, and workload identities.
- Avoid broad cluster-admin grants.
- Review service-account token usage and projected token configuration.
- Audit permissions and test effective access.

```bash
kubectl auth can-i get pods -n <namespace> --as=<identity>
kubectl get roles,rolebindings -A
kubectl get clusterroles,clusterrolebindings
kubectl auth can-i '*' '*' --as=<identity>
```

## 4. Workload identity

A Pod should use a workload identity rather than long-lived cloud credentials embedded in images or environment variables.

On EKS, common options include IAM Roles for Service Accounts (IRSA) and EKS Pod Identity. Both associate workload identity with AWS permissions, but their setup, credential delivery, trust, and operational behavior differ. Evaluate the supported mechanism and its prerequisites for the target cluster.

Apply least privilege to IAM policies and Kubernetes service-account permissions. A service account name alone is not proof that the workload has only the intended AWS permissions.

## 5. Pod and container hardening

Prefer:
- Run as non-root where possible.
- Set allowPrivilegeEscalation: false.
- Drop Linux capabilities not required.
- Use read-only root filesystems where practical.
- Set seccomp profiles (for example, RuntimeDefault).
- Avoid privileged containers and host namespaces unless justified.
- Restrict hostPath mounts.
- Pin and scan images; use trusted registries and provenance controls.
- Define resource requests/limits and security contexts.

Example:

```yaml
securityContext:
  runAsNonRoot: true
  runAsUser: 10001
  allowPrivilegeEscalation: false
  readOnlyRootFilesystem: true
  capabilities:
    drop: ["ALL"]
  seccompProfile:
    type: RuntimeDefault
```

Validate compatibility with the application before enforcing controls cluster-wide.

## 6. Pod Security Standards

Pod Security Standards define Privileged, Baseline, and Restricted profiles. Pod Security Admission can enforce/audit/warn at namespace level using labels. They are a baseline, not a complete security system.

## 7. Secrets

Kubernetes Secret objects are API resources and are not automatically safe merely because values are base64-encoded. Protect them with:
- Encryption at rest for etcd.
- Tight RBAC and audit logging.
- External secret managers or CSI integrations where appropriate.
- Rotation, short-lived credentials, and least privilege.
- Avoiding secrets in Git, image layers, logs, command-line arguments, and CI output.

## 8. Network and policy controls

Use namespace segmentation, default-deny network policies where supported, explicit application flows, ingress/egress controls, and service-mesh authorization where appropriate.

Know the distinction:
- NetworkPolicy: usually L3/L4 Pod traffic policy enforced by the CNI.
- Security groups/firewalls: cloud or network boundary controls.
- Istio AuthorizationPolicy: identity/context-aware authorization at the mesh proxy layer, subject to traffic path and mesh configuration.

These controls complement rather than automatically replace one another.

## 9. Admission and policy as code

Policy tools such as Kyverno or OPA Gatekeeper can validate or mutate resources and enforce standards. Consider:
- Fail-open versus fail-closed behavior.
- Webhook availability and latency.
- Exemptions and break-glass process.
- Audit-only rollout before enforcement.
- Policy versioning and tests.
- Avoiding policies that block critical recovery operations.

A broken admission webhook can block API writes; it is a platform availability concern as well as a security control.

## 10. Interview prompts

- Explain the request path through authentication, authorization, admission, and persistence.
- How do RoleBindings and ClusterRoleBindings differ?
- How would you provide AWS access to Pods without static credentials?
- What does runAsNonRoot protect against, and what does it not protect against?
- How do you roll out a restrictive policy safely across hundreds of namespaces?
- How would you respond to a leaked Kubernetes service-account token?
