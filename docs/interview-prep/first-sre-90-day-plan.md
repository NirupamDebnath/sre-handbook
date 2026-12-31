# Building an SRE Function from Scratch: First 90 Days

## Interview scenario

**Question:** You join an organisation as its first Site Reliability Engineer. Several engineering teams own production applications, AWS infrastructure and monitoring already exist, but there are no formal SLOs, consistent incident-management practices or established SRE operating model. How would you establish SRE during your first 90 days?

**Core message:** Start with business-critical services and the current state, not with a tool rollout. Establish shared ownership with engineering, reduce the highest risks, introduce measurable reliability practices and create a realistic plan to scale.

The 30/60/90-day structure below is a planning framework, not a rigid sequence. Discovery, incident readiness and stakeholder engagement should continue throughout all three phases.

---

## 1. Days 1–30: Discover, build relationships and assess risk

### Objectives

- Understand business priorities and critical customer journeys.
- Map applications, dependencies, infrastructure and operational ownership.
- Establish a baseline of reliability and operational maturity.
- Identify immediate risks that need action before the full SRE programme is in place.

### Activities

**Stakeholder and service discovery**

- Meet engineering leaders, application owners, product, infrastructure, security and support teams.
- Understand who owns each service, who deploys it and who responds when it fails.
- Identify critical customer journeys such as sign-in, product discovery, checkout, payment, order processing and inventory, where applicable.
- Agree on a common definition of a customer-impacting incident.

**Architecture and operational assessment**

- Review application and dependency diagrams, AWS accounts and network boundaries, EKS clusters, databases, caches, queues, external providers and deployment pipelines.
- Understand service-to-service dependencies and single points of failure.
- Review deployment frequency, rollback mechanisms, release approvals and environment parity.
- Examine incident history, recurring failure modes, on-call arrangements, escalation paths and existing runbooks.

**Observability assessment**

- Inventory existing metrics, logs, traces, dashboards and alert routes.
- Check whether telemetry is correlated across services and whether teams can trace a customer request end to end.
- Review alert volume, false positives, missing alerts, detection delays and alerts without clear owners or runbooks.
- Distinguish infrastructure signals from user-visible service health.

**Initial risk reduction**

- Identify critical alerts and escalation gaps.
- Confirm how to declare an incident, engage the right responders and communicate status.
- Address urgent risks discovered during assessment rather than waiting until day 30.

### Deliverables by day 30

1. Service catalogue with owners, criticality and key dependencies.
2. Current-state reliability and operational maturity assessment.
3. Incident and alerting baseline, including recurring failure themes.
4. Prioritised reliability risk register with owners and proposed actions.
5. Initial stakeholder agreement on the first services to improve.

---

## 2. Days 31–60: Establish the SRE foundations

### Objectives

- Define reliability in terms of customer and business outcomes.
- Improve the ability to detect, diagnose and respond to failures.
- Agree on initial reliability objectives with service owners.
- Establish repeatable incident and operational practices.

### Activities

**SLIs and SLOs**

- Select a small number of critical services or customer journeys for an initial SLO pilot.
- Define user-centred SLIs such as successful request rate, latency, correctness and availability.
- Agree on measurement windows, eligible traffic, exclusions and data sources.
- Propose realistic SLO targets using historical performance and business requirements; avoid selecting arbitrary targets.
- Explain error budgets as a mechanism to balance reliability and delivery risk.
- Keep service owners accountable for service behaviour; SRE enables measurement, coaching and reliability improvements.

**Observability and alerting**

- Define a common telemetry baseline for metrics, logs and distributed traces.
- Prioritise golden signals: latency, traffic, errors and saturation.
- Build service-level dashboards around customer journeys and dependencies.
- Route actionable alerts to an accountable team and link alerts to runbooks.
- Prefer symptom-based paging for customer-impacting conditions; use diagnostic signals to help responders investigate.
- Set standards for telemetry quality, cardinality, retention, access and sensitive-data handling.

**Incident management**

- Define severity levels, incident roles, escalation paths and communication expectations.
- Establish an incident commander role for significant incidents.
- Create a consistent timeline, decision log and customer-impact assessment.
- Introduce blameless post-incident reviews with actions that have owners and due dates.
- Track repeat incidents and whether corrective actions actually reduce recurrence.

**Toil and automation**

- Identify repetitive, manual and error-prone operational work.
- Prioritise automation by risk reduction, frequency, effort and expected return.
- Examples may include safe operational runbooks, deployment checks, capacity reports and automated evidence collection.
- Measure toil before claiming improvement.

**Team and tooling plan**

- Identify capability gaps and propose a hiring sequence based on service scope and operating hours.
- Evaluate existing tools before introducing new ones; avoid creating parallel monitoring platforms without a clear reason.
- Define the minimum viable SRE operating model and responsibilities shared with application teams.

### Deliverables by day 60

1. Initial SLI/SLO proposals agreed with owners for pilot services.
2. Observability and alerting improvement backlog, with priority fixes implemented where feasible.
3. Incident response and postmortem standards.
4. Toil baseline and automation priorities.
5. SRE capability, hiring and tooling recommendations.

---

## 3. Days 61–90: Pilot, measure and scale

### Objectives

- Demonstrate that SRE practices improve outcomes.
- Move from assessment and design into repeatable operation.
- Establish a sustainable roadmap and governance model.

### Activities

**Run the SLO pilot**

- Publish SLO dashboards for the selected services.
- Review error-budget consumption with service owners.
- Use error-budget policy to inform release and remediation decisions; do not turn the SLO into a punitive score.
- Validate that the SLI reflects actual customer experience and refine it when necessary.

**Improve resilience**

- Prioritise the highest-risk failure modes from the assessment.
- Review dependency timeouts, retries, circuit breaking, load shedding and graceful degradation.
- Validate backup and restore procedures, recovery objectives and disaster-recovery assumptions.
- Review capacity limits, scaling behaviour and peak-load readiness.
- Run controlled failure or recovery exercises where safe and approved.

**Operationalise the model**

- Hold regular reliability reviews with application teams.
- Establish production readiness criteria for new or materially changed services.
- Track incident trends, SLO performance, alert quality, toil and reliability action completion.
- Agree on service ownership and escalation responsibilities across teams.
- Define how SRE participates in architecture reviews and major changes.

**Scale the function**

- Present a 6–12-month roadmap based on business criticality and evidence from the pilot.
- Propose team roles and hiring priorities based on service coverage, workload and on-call sustainability.
- Establish leadership reporting that connects reliability indicators to customer impact and engineering outcomes.

### Deliverables by day 90

1. SLO pilot operating for selected critical services.
2. Improved alerting and incident-response practices.
3. Documented production-readiness and reliability review process.
4. Prioritised resilience, capacity and automation backlog.
5. Reliability scorecard with baseline measurements and trends.
6. Agreed SRE team and 6–12-month maturity roadmap.

---

## 4. Example 90-day scorecard

Do not promise arbitrary percentage improvements before establishing a baseline. Agree on measures and targets with stakeholders after discovery.

| Area | Baseline to establish | Evidence of progress |
|---|---|---|
| Service ownership | Services without clear owners | Critical services have named owners and escalation paths |
| Customer reliability | Current availability and latency | SLIs and pilot SLOs are measured and reviewed |
| Incident response | Detection, acknowledgement and restoration times | Clear roles, timelines and repeatable response |
| Alert quality | Actionable versus noisy alerts | Fewer unactionable pages and better runbook coverage |
| Observability | Coverage of metrics, logs and traces | Critical journeys can be investigated end to end |
| Toil | Time spent on repetitive operations | Prioritised automation with measured time or risk reduction |
| Resilience | Known failure modes and recovery gaps | High-priority risks have owners, tests and remediation plans |
| Team maturity | Capability and coverage gaps | Hiring and ownership roadmap agreed |

Use MTTR carefully: define whether it means mean time to detect, acknowledge, mitigate or restore. A single MTTR number can hide important differences.

---

## 5. How to answer the interviewer in approximately two minutes

> Since I would be the first SRE, I would not start by introducing a new monitoring tool. My first objective would be to understand the business-critical services, the existing engineering practices and the biggest reliability risks.
>
> I would structure the first 90 days into three overlapping phases.
>
> In the first 30 days, I would focus on discovery. I would meet engineering, product, infrastructure and security stakeholders; map the critical customer journeys, application dependencies and service ownership; and review the AWS and Kubernetes architecture, deployment processes, incident history and existing observability. I would produce a current-state assessment and a prioritised risk register. If I found an immediate incident-response or reliability gap, I would address it rather than wait for the assessment to finish.
>
> From days 31 to 60, I would establish the foundations. I would work with service owners to select a small number of critical services and define meaningful SLIs and initial SLOs based on customer experience and historical data. In parallel, I would improve metrics, logs and traces, make alerting actionable, establish incident roles and blameless postmortems, and identify repetitive operational work that is worth automating.
>
> From days 61 to 90, I would operationalise the practices through an SLO pilot, regular reliability reviews, targeted resilience and capacity improvements, and production-readiness standards. Since further SRE hiring is planned, I would also propose the team structure and capability roadmap based on the actual service scope and on-call needs.
>
> At the end of 90 days, I would aim to have clear service ownership, an evidence-based view of reliability, initial SLOs operating for selected services, better incident practices and a prioritised 6–12-month roadmap.
>
> My goal would be to make reliability a shared engineering responsibility, with SRE enabling teams to build and operate dependable services rather than becoming a separate team that only reacts to production incidents.

---

## 6. Common interviewer challenges

### “Why not implement monitoring first?”

Monitoring tools do not tell us by themselves what matters. First identify the critical services, customer journeys and failure modes. Then use existing tools or add capabilities to close specific visibility gaps. Immediate safety and incident-response gaps should still be addressed early.

### “Why wait until day 60 to define SLOs?”

Do not wait. Start SLO conversations during discovery. The first month is for identifying candidate services, stakeholders and available data; the following phase is for agreeing and implementing initial SLOs.

### “What if teams do not want SLOs?”

Start with their pain points: customer complaints, incidents, release risk and unclear priorities. Use historical data to propose a useful first SLI, keep the pilot small and show how the information helps teams make decisions. SLOs should be co-owned, not imposed as a compliance exercise.

### “What if there is already Datadog, Prometheus or another monitoring platform?”

Assess coverage, adoption, cost, operational ownership and gaps before selecting or replacing tools. Consolidate only when there is a clear benefit. The objective is reliable observability, not tool standardisation for its own sake.

### “How do you prove SRE is adding value?”

Show evidence: customer-facing SLO performance, incident impact and recurrence, time to detect and restore, alert actionability, toil reduction, resilience gaps closed and release-risk decisions informed by error budgets. Compare against an established baseline.

### “What if you are the only SRE initially?”

Prioritise critical services and sustainable operating hours. Establish shared ownership with development and operations teams, automate repeatable work and create an evidence-based hiring proposal. Do not silently accept an unsustainable 24/7 single-person support model.

---

## 7. Interview pitfalls to avoid

- Do not equate pod health or CPU utilisation with customer-facing reliability.
- Do not introduce SLO targets without understanding business requirements and historical data.
- Do not promise a specific availability improvement before measuring the baseline.
- Do not make SRE solely responsible for service reliability; service teams must share ownership.
- Do not replace existing tools just to create a new platform.
- Do not postpone incident readiness until the end of the 90-day plan.
- Do not claim success based only on dashboards created or tools deployed.

## 8. Key principle to remember

**SRE is an engineering approach to managing service reliability. It is not simply monitoring, infrastructure support or incident response.**

The first 90 days should establish the conditions for sustainable reliability: clear ownership, customer-centred objectives, actionable telemetry, effective incident response, automation and an evidence-based improvement roadmap.
