# Lead SRE interview roadmap

## What the interviewer is hiring for

A Lead SRE combines reliability engineering, production ownership, platform engineering, technical leadership and business communication. Connect customer impact, architecture, engineering priorities and operational cost.

## Priority matrix

| Priority | Domain | Demonstrate |
|---|---|---|
| P0 | SRE/SLO/error budgets | Measurable reliability policy and feature-velocity trade-offs |
| P0 | AWS/EKS/Kubernetes | Production architecture and failure-mode reasoning |
| P0 | Incident/RCA | Structured response, safe mitigation, systemic corrective actions |
| P0 | Observability | Trace user impact across metrics, logs and traces |
| P1 | Linux/networking | Diagnose CPU, memory, disk, DNS, TCP and saturation |
| P1 | CI/CD/GitOps/IaC | Secure progressive delivery and recover from failed changes |
| P1 | Python/Bash/Go | Safe, tested automation |
| P1 | Leadership | Standards, mentoring, prioritization and executive communication |

## One-day revision plan

- 60 min: SLOs, error budgets, availability math and incident learning.
- 90 min: EKS architecture, networking, scheduling, upgrades and scaling.
- 60 min: observability, RED/USE, OpenTelemetry and Datadog mapping.
- 60 min: incident scenarios and one sanitized production story.
- 45 min: Terraform, GitOps, CI/CD and deployment strategies.
- 45 min: Linux/networking and Python scripting drills.
- 30 min: leadership stories and questions for the panel.

## Universal troubleshooting framework

1. Confirm severity, affected journeys, regions/tenants and start time.
2. Check recent changes: deploys, config, traffic, dependencies and infrastructure events.
3. Inspect golden signals and saturation; compare healthy and unhealthy cohorts.
4. Form multiple hypotheses and choose the cheapest discriminating test.
5. Mitigate with a reversible action: rollback, shed load, fail over, disable a feature or scale within safe limits.
6. Validate user-visible recovery and monitor for regression.
7. Preserve evidence, identify contributing conditions and assign prevention work.

Do not start with a restart or scale-up before establishing scope and evidence.

## Architecture answer framework

Clarify requirements (RTO/RPO, SLO, peak traffic, consistency, security, regions and budget); classify workloads; draw ingress, compute, state, dependencies, identity, observability and delivery; cover AZ/region failure, overload, bad deploy and data recovery; explain operations and trade-offs.

## Strong questions for the interviewer

1. Which customer journeys and services are most critical?
2. How are SLOs and error budgets used in prioritization today?
3. Is SRE embedded, centralized, or a hybrid model?
4. What are the largest reliability constraints: architecture, delivery, observability, capacity or ownership?
5. What outcomes would define success for this Lead SRE in six months?
