# Distributed systems reliability and resilience

## Why distributed systems fail

A service depends on networks, processes, queues, databases, caches, identity systems and third-party APIs. Dependencies can be slow rather than unavailable; partial failure is often more dangerous than a clean failure.

## Resilience patterns

| Pattern | Purpose | Risk / caveat |
|---|---|---|
| Timeout | Bound resource occupancy | Too short causes false failures; too long amplifies queues |
| Retry | Recover transient faults | Retry storms and duplicate side effects |
| Exponential backoff + jitter | Spread retry load | Needs attempt/deadline limits |
| Circuit breaker | Stop calls to failing dependency | Recovery probes and half-open state need care |
| Bulkhead | Isolate resource pools | Capacity fragmentation |
| Load shedding | Protect core service under overload | Define what can be degraded |
| Queue buffering | Decouple producer/consumer | Backlog, ordering and poison messages |
| Idempotency key | Make repeated operation safe | Key scope/retention and consistency |
| Rate limiting | Bound demand | Fairness and distributed coordination |
| Hedged request | Reduce tail latency | Can amplify load; use only with spare capacity |

## Deadline propagation and retries

Set an end-to-end deadline and allocate smaller timeouts to downstream calls. Pass remaining time across hops. Retry only when the operation is safe and the failure plausibly transient. Use a retry budget and jitter; never retry indefinitely.

For payment operations, a timeout does not prove the operation failed. Use idempotency keys and query operation status before a new side effect.

## Overload and queueing

As arrival rate approaches service capacity, queueing delay can rise sharply. Monitor queue depth, oldest message age, concurrency, rejection rate, thread/connection pools and downstream latency. Scale consumers only when downstream capacity can absorb them.

```mermaid
flowchart LR
  A[API request] --> B[Service]
  B --> T{Deadline remaining?}
  T -- no --> E[Bounded failure]
  T -- yes --> CB{Circuit open?}
  CB -- yes --> F[Fallback / reject]
  CB -- no --> D[Dependency call]
  D -->|success| OK[Return success]
  D -->|transient failure and retry budget| R[Backoff + jitter]
  R --> T
  D -->|persistent failure| O[Open circuit / alert]
  O --> F
```

## Multi-region considerations

Choose active-active, active-passive or pilot-light based on RTO/RPO, consistency, complexity and cost. Consider global routing, identity, secrets, replication lag, write ownership, split brain, dependency region support, observability continuity and failback. A replicated database alone does not provide application DR.

## Interview prompts

- A downstream API becomes slow but not down. How do you protect callers?
- When are retries harmful?
- How do you handle duplicate queue delivery?
- How do you protect checkout during partial dependency failure?
- How would you prove regional failover is safe?

## References

- [Google SRE: Addressing cascading failures](https://sre.google/sre-book/addressing-cascading-failures/)
- [AWS Well-Architected Reliability Pillar](https://docs.aws.amazon.com/wellarchitected/latest/reliability-pillar/welcome.html)
- [AWS Builders' Library](https://aws.amazon.com/builders-library/)
