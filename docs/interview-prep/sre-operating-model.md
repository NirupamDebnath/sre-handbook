# SRE operating model: SLIs, SLOs, error budgets and toil

## Start with the user journey

Reliability must describe what users experience, not merely whether infrastructure is green. Define a service boundary and critical journeys (browse catalogue, add to cart, checkout, payment confirmation). Identify eligible events and measurable good events.

| SLI | Example definition | Common trap |
|---|---|---|
| Availability | Good requests / eligible requests | Counting health checks as user traffic |
| Latency | Fraction of requests below threshold | Using only average latency |
| Correctness | Valid results / eligible results | Ignoring stale or incorrect responses |
| Freshness | Data age below agreed threshold | Measuring pipeline uptime only |
| Durability | Successfully retained records / committed records | Treating backup success as restore proof |

## SLO calculation

For N eligible events and G good events: SLI = G / N. Error budget fraction = 1 - SLO target.

A 99.9% SLO has a 0.1% budget. Over a 30-day month (43,200 minutes), that is 43.2 minutes of equivalent unavailability for a time-based availability SLI. For request-based SLOs, the budget is a fraction of eligible requests, not automatically minutes.

| SLO | Monthly error budget (30 days, time-based) |
|---|---:|
| 99% | 7 h 12 m |
| 99.9% | 43 m 12 s |
| 99.95% | 21 m 36 s |
| 99.99% | 4 m 19 s |

## Error-budget policy

An error budget is a decision mechanism, not a punishment. When burn is high: validate telemetry and SLO correctness; identify contributors (deployments, dependencies, capacity, incidents or demand); prioritize reliability work; apply the agreed policy (reduce risky changes, require canaries or pause non-critical releases when thresholds are crossed); communicate the trade-off and review policy after recovery.

Use multi-window burn-rate alerts. Fast burn can page; slow burn can create a ticket. Avoid paging on every small SLI fluctuation.

Burn rate = observed error rate / allowed error rate. For a 30-day 99.9% SLO, if the service produces 1% bad events against a 0.1% allowed error ratio, burn rate is 10x. Sustained 10x burn spends the monthly budget in roughly three days.

## Toil and automation

Toil is repetitive, manual, automatable work that scales with service growth and provides little enduring value. Examples include repeated deploy checks, routine credential rotation, ticket triage and manual capacity reports. Prioritize using frequency × time × failure risk. Automate with idempotency, bounded retries, dry-run/preview, explicit scope, least privilege, rate/concurrency limits, audit logs and human approval for high-impact actions.

## Reliability review scorecard

Track SLO attainment and burn, customer-impacting incidents, detection/restore time, repeat incidents, change failure rate, deployment lead time, alert actionability, toil hours, capacity headroom, recovery-test success and open high-risk actions.

Do not use MTTR alone to rank teams; incentives can encourage premature closure or hide customer impact.
