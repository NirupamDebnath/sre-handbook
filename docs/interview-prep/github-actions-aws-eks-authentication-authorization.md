# Secure GitHub Actions authentication and authorization for Amazon EKS

## 1. Recommended design

Use GitHub Actions OIDC federation to obtain short-lived AWS credentials, then use an EKS Access Entry and Kubernetes RBAC to authorize deployment operations. Do not store long-lived AWS access keys or kubeconfig credentials in GitHub Secrets.

Separate the concerns:

1. **GitHub identity:** GitHub issues an OIDC JWT to a workflow that has `id-token: write`.
2. **AWS trust:** IAM validates the token issuer, audience and subject claims before allowing `sts:AssumeRoleWithWebIdentity`.
3. **AWS authorization:** The assumed role receives only the AWS API permissions needed for the workflow, commonly `eks:DescribeCluster` for kubeconfig generation.
4. **EKS authentication:** An EKS Access Entry maps the IAM role to a Kubernetes identity/group.
5. **Kubernetes authorization:** Kubernetes RBAC grants that group only the namespace/resource/verb permissions needed to deploy.
6. **Release governance:** GitHub branch protection, CODEOWNERS, environment approvals and artifact controls decide which code is allowed to use the production identity.

Authentication answers “who is calling?” Authorization answers “what may that identity do?”

## 2. Reference flow

```mermaid
flowchart TD
  A["Protected GitHub repository / workflow"] --> B["GitHub OIDC JWT"]
  B --> C["AWS IAM OIDC provider"]
  C --> D{"Trust policy validates issuer, aud and sub"}
  D -->|valid| E["Assume deployment IAM role"]
  D -->|invalid| X["STS denies request"]
  E --> F["AWS permissions: eks:DescribeCluster"]
  E --> G["EKS Access Entry"]
  G --> H["Kubernetes group mapping"]
  H --> I["Namespace-scoped Kubernetes RBAC"]
  I --> J["EKS API server"]
  J --> K["Approved Helm / kubectl deployment"]
```

The GitHub job does not receive a cluster-admin identity. It gets a role for a specific deployment purpose and environment.

## 3. Identity and role strategy

Create separate roles for distinct trust boundaries. A practical baseline:

| Role | Trusted workflow | Permission boundary |
|---|---|---|
| `gha-eks-dev-deploy` | Dev deployment workflow | Dev namespaces only |
| `gha-eks-stage-deploy` | Approved staging environment | Staging namespaces only |
| `gha-eks-prod-deploy` | Protected production environment | Production namespaces only |
| `gha-infra-plan` | IaC plan workflow | Read-only AWS discovery |
| `gha-infra-apply` | Protected infra apply workflow | Explicitly scoped infrastructure mutations |

Do not reuse one highly privileged role across all environments. Prefer separate AWS accounts for production and non-production where feasible. For stronger isolation, separate clusters and deployment roles by security boundary.

For a GitOps model, the GitHub role may only update a controlled Git repository or artifact location; Argo CD running inside the cluster performs reconciliation. This reduces direct GitHub-to-cluster access and is often preferable for production.

## 4. Configure GitHub OIDC in AWS IAM

### 4.1 OIDC provider

The AWS account needs the GitHub OIDC provider:

- Provider URL: `https://token.actions.githubusercontent.com`
- Audience: `sts.amazonaws.com`

Create it once per AWS account if it does not already exist. Confirm the provider ARN and thumbprint configuration using current AWS guidance; do not blindly recreate an existing provider.

### 4.2 Trust policy: restrict the subject

Example trust policy for a production GitHub Environment named `production`:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "GitHubActionsProductionEnvironment",
      "Effect": "Allow",
      "Principal": {
        "Federated": "arn:aws:iam::123456789012:oidc-provider/token.actions.githubusercontent.com"
      },
      "Action": "sts:AssumeRoleWithWebIdentity",
      "Condition": {
        "StringEquals": {
          "token.actions.githubusercontent.com:aud": "sts.amazonaws.com",
          "token.actions.githubusercontent.com:sub": "repo:YOUR_ORG/YOUR_REPO:environment:production"
        }
      }
    }
  ]
}
```

Replace the account, organization and repository placeholders. The subject is exact and case-sensitive.

Alternative: bind directly to a protected branch, without a GitHub Environment:

```json
"token.actions.githubusercontent.com:sub": "repo:YOUR_ORG/YOUR_REPO:ref:refs/heads/main"
```

Important distinctions:
- When a job references a GitHub Environment, the OIDC subject normally uses the environment form, not the branch form. Protect the environment with required reviewers and deployment branch restrictions.
- When no environment is used, a branch-specific subject can bind the role to the protected branch.
- Avoid broad wildcards such as `repo:YOUR_ORG/*` or `repo:YOUR_REPO:*` for privileged roles.
- Validate all claims that are relevant to your trust boundary. The audience must be `sts.amazonaws.com`.
- Do not trust pull-request code from forks with production deployment credentials.

## 5. AWS IAM permission policy

For a workflow that only needs to generate kubeconfig for one cluster, keep the AWS identity policy small:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "DescribeTargetCluster",
      "Effect": "Allow",
      "Action": "eks:DescribeCluster",
      "Resource": "arn:aws:eks:ap-south-1:123456789012:cluster/prod-platform"
    }
  ]
}
```

The role's Kubernetes permissions are granted separately through the EKS access entry and Kubernetes RBAC. Do not add broad IAM actions such as `eks:*`, `iam:*` or administrative policies just to make kubectl work.

If the same workflow provisions AWS infrastructure, use a separate infrastructure role with a reviewed policy and a distinct approval boundary. Avoid combining Terraform administrator permissions with routine application deployment permissions.

## 6. EKS Access Entry and Kubernetes RBAC

### 6.1 Enable EKS access entries

EKS access entries require the cluster authentication mode to support the EKS API (for example, `API` or `API_AND_CONFIG_MAP`). Plan the migration carefully if the cluster currently relies on the legacy `aws-auth` ConfigMap. Do not remove existing mappings until they have been migrated and tested.

Create an access entry for the IAM role and map it to a Kubernetes group:

```bash
aws eks create-access-entry \
  --cluster-name prod-platform \
  --principal-arn arn:aws:iam::123456789012:role/gha-eks-prod-deploy \
  --kubernetes-groups github-actions-prod-deployer \
  --type STANDARD
```

The role's trust policy decides which GitHub workflow may assume the role. The access entry maps that AWS role to a Kubernetes identity. RBAC then decides what that identity may do.

Do not attach the EKS `AmazonEKSClusterAdminPolicy` for ordinary application deployment. Access policies can be useful for predefined access, but namespace-scoped RBAC is more precise when the deployment permissions need tight resource/verb control.

### 6.2 Namespace-scoped Role and RoleBinding

Example allowing a deployment identity to manage common application resources in one namespace:

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: github-actions-deployer
  namespace: payments
rules:
  - apiGroups: ["", "apps"]
    resources:
      - configmaps
      - services
      - deployments
      - replicasets
      - pods
    verbs: ["get", "list", "watch", "create", "update", "patch", "delete"]
  - apiGroups: ["", "autoscaling"]
    resources:
      - horizontalpodautoscalers
    verbs: ["get", "list", "watch", "create", "update", "patch", "delete"]
  - apiGroups: ["networking.k8s.io"]
    resources:
      - ingresses
    verbs: ["get", "list", "watch", "create", "update", "patch", "delete"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: github-actions-deployer
  namespace: payments
subjects:
  - kind: Group
    name: github-actions-prod-deployer
    apiGroup: rbac.authorization.k8s.io
roleRef:
  kind: Role
  name: github-actions-deployer
  apiGroup: rbac.authorization.k8s.io
```

This is an illustrative starting point, not a universal production role. Helm may need additional resources depending on the chart, hooks and release storage. Add only the API groups, resources and verbs the release actually needs.

Avoid granting:
- Secrets read access unless the deployment process genuinely requires it.
- Roles, RoleBindings, ClusterRoles or ClusterRoleBindings.
- Nodes, namespaces, CRDs or cluster-scoped resources.
- Impersonation, CSR approval or privileged pod creation.

A permission to create Pods or patch Deployments can still be powerful: a workload might mount service-account tokens or access namespace secrets depending on the cluster's admission and workload policies. Use Pod Security Admission, admission policies, service-account restrictions and network policy as additional controls.

### 6.3 Validate the effective permissions

After assuming the role and connecting to the cluster:

```bash
kubectl auth can-i create deployments -n payments
kubectl auth can-i get secrets -n payments
kubectl auth can-i create clusterrolebindings
kubectl auth can-i '*' '*' --all-namespaces
```

Expected for the example: deployment creation is allowed; secret reads and cluster-wide privilege changes are denied. Test both positive and negative permissions in CI or a controlled validation job.

## 7. GitHub Actions workflow

Example production deployment workflow. Pin third-party actions to reviewed full commit SHAs in production; the version tags below are readable placeholders and should be replaced with verified SHAs.

```yaml
name: Deploy to EKS

on:
  push:
    branches: [main]
    paths:
      - "k8s/**"
      - "helm/**"
  workflow_dispatch:

permissions:
  contents: read

jobs:
  deploy:
    runs-on: ubuntu-latest
    environment: production
    permissions:
      contents: read
      id-token: write
    steps:
      - name: Checkout
        uses: actions/checkout@v4

      - name: Configure AWS credentials using OIDC
        uses: aws-actions/configure-aws-credentials@v4
        with:
          role-to-assume: arn:aws:iam::123456789012:role/gha-eks-prod-deploy
          aws-region: ap-south-1
          role-session-name: gha-${{ github.run_id }}-${{ github.run_attempt }}

      - name: Verify caller identity
        run: aws sts get-caller-identity

      - name: Configure kubeconfig
        run: aws eks update-kubeconfig --name prod-platform --region ap-south-1

      - name: Verify Kubernetes identity and permissions
        run: |
          kubectl auth can-i patch deployments -n payments
          kubectl auth can-i get secrets -n payments

      - name: Deploy
        run: kubectl apply --dry-run=server -f k8s/
      # Replace with a controlled release step after validation, e.g. Helm upgrade.
```

The example intentionally shows a server-side dry run rather than automatically applying arbitrary repository manifests. In a real release, validate and deploy a pinned, reviewed artifact or Helm chart version. Ensure the workflow cannot deploy unreviewed pull-request content to production.

## 8. Production hardening controls

### GitHub repository controls
- Protect `main`; require pull-request reviews and required status checks.
- Use CODEOWNERS for workflow files, IAM policy, Helm charts and production manifests.
- Protect the `production` Environment with required reviewers and branch/tag restrictions.
- Restrict who can create or approve production deployments.
- Set minimal workflow permissions at workflow/job level.
- Pin third-party actions to full commit SHAs and review upgrades.
- Use reusable workflows from a centrally controlled repository where suitable.
- Do not run privileged deployment jobs for untrusted fork pull requests.
- Separate build/test from production deployment; promote immutable artifacts rather than rebuilding per environment.

### AWS and EKS controls
- Use exact OIDC subject conditions and the correct audience.
- Use one role per environment, cluster boundary or deployment trust domain.
- Scope AWS policies to exact resources and actions.
- Use EKS access entries and Kubernetes RBAC; avoid cluster-admin for CI.
- Restrict who can change IAM trust policies, access entries and RBAC bindings.
- Use CloudTrail and EKS audit logs to attribute activity.
- Apply admission policies and Pod Security controls to constrain what a deployer can run.
- Rotate no static AWS keys because none are stored; short-lived STS sessions expire automatically.
- Monitor role assumptions, denied API calls and unexpected deployment activity.

### Artifact and supply-chain controls
- Build once and promote the same immutable image digest across environments.
- Scan images and dependencies before release.
- Generate provenance/SBOM and verify signatures where the platform supports it.
- Deploy by digest rather than mutable tags such as `latest`.
- Restrict ECR push and pull permissions independently from cluster deployment permissions.

## 9. Direct deployment versus GitOps

| Model | GitHub Actions responsibility | Cluster responsibility | Best fit |
|---|---|---|---|
| Direct deployment | Assume role, connect to EKS, run Helm/kubectl | Run workloads | Small/simple platform or controlled pipeline |
| GitOps | Test and publish versioned config/artifact; update approved Git source | Argo CD reconciles desired state | Multi-team, production, auditable platform |

For a mature multi-team EKS platform, prefer GitOps for production. GitHub Actions should not need broad, persistent cluster credentials. Argo CD should use a dedicated in-cluster service account and AppProject boundaries to restrict source repositories, destination clusters/namespaces and resource kinds. Keep human break-glass access separate and audited.

## 10. Common failure modes

| Symptom | Likely cause | Diagnostic |
|---|---|---|
| STS AccessDenied | OIDC subject/audience mismatch or trust policy issue | Inspect role trust conditions and workflow claims |
| No OpenIDConnect provider | Provider missing in the AWS account | Check IAM OIDC provider |
| aws eks update-kubeconfig denied | Missing eks:DescribeCluster | Inspect IAM policy and target cluster ARN |
| Kubernetes Unauthorized | IAM role has no valid EKS access entry/mapping | Check access entry, principal ARN and auth mode |
| Kubernetes Forbidden | Authenticated identity lacks RBAC permission | Use kubectl auth can-i and inspect RoleBinding |
| Works on dev, fails on prod | Environment subject or role mapping differs | Compare environment protection and trust policy |
| Workflow unexpectedly gets broader access | Wildcard trust, admin access policy or broad group binding | Audit IAM trust, access entries and RBAC |
| Helm release fails on a resource | RBAC missing a required API resource/verb | Inspect forbidden error; grant only exact missing permission |

## 11. Implementation sequence

1. Inventory repositories, branches, environments, clusters, namespaces and deployment operations.
2. Decide direct deployment versus GitOps; choose GitOps for production where practical.
3. Create the GitHub OIDC provider in each AWS account.
4. Create separate IAM roles and exact trust policies per environment/trust boundary.
5. Attach minimal AWS identity policies.
6. Enable EKS access entries and create role-to-group mappings.
7. Create namespace-scoped RBAC and test allowed and denied operations.
8. Add GitHub Environments, reviewers, branch restrictions and protected workflow files.
9. Build and scan immutable artifacts; promote by digest.
10. Enable CloudTrail, EKS audit logs and alerting for role assumptions and authorization failures.
11. Test credential expiry, revoked access, untrusted PR behavior, denied operations and break-glass procedures.
12. Document ownership and periodically review role trust, RBAC and workflow permissions.

## 12. Interview answer

**Question: How would you securely allow GitHub Actions to deploy applications to EKS?**

“I would avoid static AWS keys and use GitHub OIDC federation. The workflow receives a short-lived JWT, and AWS IAM validates the issuer, audience and exact repository/environment subject before allowing the workflow to assume a dedicated deployment role. The IAM policy only grants required AWS API access, typically DescribeCluster for kubeconfig generation. EKS Access Entries map that IAM role to a Kubernetes group, and namespace-scoped RBAC grants only the deployment verbs and resources required. Production uses protected GitHub Environments, required approvals, branch restrictions, immutable image digests and audited deployments. For a larger platform, I would prefer GitOps so GitHub Actions promotes desired state and Argo CD performs reconciliation with its own scoped service account.”

Follow-up topics to prepare:
- Difference between IAM authentication and Kubernetes RBAC authorization.
- OIDC issuer, audience and subject claims.
- GitHub Environment subject versus branch subject.
- EKS Access Entries versus legacy aws-auth.
- Why IAM `eks:DescribeCluster` does not grant Kubernetes admin.
- How Helm changes the RBAC requirements.
- How to prevent a compromised workflow from assuming production roles.
- Direct deploy versus Argo CD reconciliation.
- Break-glass access and audit evidence.

## Further reading

- [GitHub Actions: OpenID Connect in AWS](https://docs.github.com/en/actions/how-tos/secure-your-work/security-harden-deployments/oidc-in-aws)
- [AWS IAM: Configuring a role for GitHub OIDC](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles_providers_create_oidc.html)
- [Amazon EKS access entries](https://docs.aws.amazon.com/eks/latest/userguide/access-entries.html)
- [EKS cluster authentication modes](https://docs.aws.amazon.com/eks/latest/userguide/cluster-auth.html)
- [Kubernetes RBAC](https://kubernetes.io/docs/reference/access-authn-authz/rbac/)
- [GitHub Environments](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments)
