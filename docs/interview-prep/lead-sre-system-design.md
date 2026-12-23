# Lead SRE system design and interview drills

## Design prompt: reliable digital commerce platform

Treat this as a generic retail platform design exercise, not a claim about Under Armour's internal systems. Clarify peak traffic, regions, SLO, checkout consistency, payment semantics, inventory correctness, RTO/RPO and data residency.

```mermaid
flowchart TB
  USER[Web / mobile customers] --> EDGE[DNS / CDN / WAF]
  EDGE --> API[API gateway / ingress]
  API --> CAT[Catalogue and search]
  API --> CART[Cart]
  API --> CHECK[Checkout orchestration]
  CHECK --> INV[Inventory reservation]
  CHECK --> PAY[Payment provider adapter]
  CHECK --> ORD[Order service]
  CAT --> CACHE[(Cache / search index)]
  CAT --> PRODUCT[(Product database)]
  CART --> CARTDB[(Cart store)]
  INV --> INVDB[(Inventory database)]
  ORD --> ORDERDB[(Order database)]
  ORD --> BUS[Event bus]
  BUS --> NOTIFY[Notifications]
  BUS --> ANALYTICS[Analytics platform]
  API -. telemetry .-> OBS[Metrics / logs / traces / SLOs]
  CHECK -. telemetry .-> OBS
  INV -. telemetry .-> OBS
  PAY -. telemetry .-> OBS
```

## Important decisions

- Catalogue reads can be cached; define freshness and invalidation.
- Inventory reservation requires atomicity/consistency appropriate to oversell risk.
- Checkout is a saga/workflow with explicit state transitions and compensating actions.
- Payment calls require idempotency and reconciliation; timeout is an unknown outcome, not proof of failure.
- Queue consumers must tolerate duplicate delivery and poison messages.
- Rate limit and shed low-priority traffic to preserve checkout.
- Use separate SLOs for browse, cart, checkout and payment confirmation.
- Protect PII/payment data; use tokenization and approved payment integrations.
- Load test realistic traffic mix, hot products, cache misses and dependency limits.

## Lead SRE system-design rubric

Cover requirements and assumptions, capacity model, architecture/data flow, availability/failure domains, security/identity, observability/SLOs, deployment/rollback, backup/restore/DR, cost/ownership and trade-offs.

## Rapid-fire interview questions

### Reliability
- Difference between availability and durability?
- How do you choose an SLO without historical data?
- How do you reduce alert fatigue without hiding failures?
- Symptom-based vs cause-based alerting?

### Kubernetes and cloud
- What happens from Pod creation to scheduling and network readiness?
- Why can a Service have zero ready endpoints?
- How do PDB, topology spread and autoscaling interact during node upgrade?
- What changes when kube-proxy is replaced by an eBPF dataplane?
- How do you diagnose intermittent CoreDNS failures?
- How do you design subnet/IP capacity for high pod density?

### Delivery
- How do you roll out a schema change safely?
- How should GitOps handle emergency changes and drift?
- What is Terraform state recovery?
- How do you verify rollback when data changes are involved?

### Observability
- What are histogram buckets and why do they matter?
- How do you avoid metric cardinality explosions?
- How do you monitor the monitoring system?
- How do you retain high-value traces within cost limits?

### Leadership
- How do you convince a product team to spend a sprint on reliability?
- What metrics would you present to a VP?
- How would you create a reliability roadmap across teams?
- How do you mentor without becoming a bottleneck?

## Executive reliability report

Report critical service SLO attainment and burn trend, customer-impacting incidents and repeat patterns, change failure rate and recovery performance, top systemic risks, capacity/resilience test results, toil removed, and decisions/funding needed with owner and target date. Avoid vanity metrics such as raw alert count without actionability or MTTR without impact context.

## Practice format

Answer one question at a time in 3–5 minutes. Expect follow-ups on scale, failure modes, security, cost, recovery and what you would measure. Draw architecture before discussing individual AWS services.
