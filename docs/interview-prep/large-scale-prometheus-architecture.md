# Designing Prometheus for large-scale environments

This guide covers scaling Prometheus from one Kubernetes cluster to a multi-cluster, multi-region metrics platform. The central interview skill is to identify the bottleneck before selecting an architecture.

## 1. Understand the scaling model

A Prometheus server discovers targets, scrapes metrics, stores time series in a local TSDB, evaluates rules and serves PromQL queries. A single instance can scale substantially, but it is not a horizontally sharded shared database by default.

Typical constraints:
- Active time-series cardinality and series churn.
- Samples ingested per second and scrape bursts.
- CPU and memory for scraping, ingestion, compaction and rule evaluation.
- Local disk capacity, IOPS and throughput.
- Expensive/high-concurrency PromQL queries.
- Number and cost of recording and alerting rules.
- Network bandwidth and remote-write queue pressure.

First establish whether the requirement is availability, ingestion scale, long retention, global querying or tenant isolation. Do not start with a product choice.

## 2. Cardinality and capacity

A time series is identified by metric name plus its complete label set. Every unique label combination creates a new series.

    http_requests_total{service="checkout",method="GET",status="200"}
    http_requests_total{service="checkout",method="GET",status="500"}

Avoid unbounded labels:
- User, request, session and trace IDs.
- Raw URLs or paths containing identifiers.
- Arbitrary exception messages.
- Ephemeral identifiers that churn rapidly.

Prefer bounded dimensions such as service, route template, method, status class, region and environment. Put unique request identifiers in logs or traces, not metric labels.

A first-order ingestion estimate:

    samples_per_second ≈ active_series / scrape_interval_seconds

For example, 2 million active series scraped every 30 seconds imply about 66,667 samples/second, before churn and scrape bursts. Estimate storage from measurements for the actual Prometheus version, label distribution and workload; don't assume a universal bytes-per-sample constant.

Useful metrics and checks:

    prometheus_tsdb_head_series
    rate(prometheus_tsdb_head_samples_appended_total[5m])
    prometheus_tsdb_head_series_created_total
    prometheus_tsdb_head_series_removed_total
    scrape_samples_scraped
    scrape_samples_post_metric_relabeling
    scrape_series_added

Use /api/v1/status/tsdb for cardinality statistics by metric and label where supported. High churn can hurt even if steady-state series count looks manageable.

## 3. Architecture evolution

### Stage A: one Prometheus per cluster

    Kubernetes targets and service discovery
                 |
             Prometheus
                 |
          Local TSDB / PVC
                 |
        Local rules and alerts
                 |
        Grafana / Alertmanager

This is a sensible starting point for small and medium clusters. Keep Prometheus close to targets. Use persistent storage and size resources from measured load.

### Stage B: shard scrape targets

Partition targets across independent Prometheus instances when one scraper is overloaded. Each shard owns a subset of targets and an independent TSDB.

    Target discovery / partitioning
          |          |          |
       Shard A    Shard B    Shard C
          |          |          |
       TSDB A     TSDB B     TSDB C
          \          |          /
           Remote write / global backend
                       |
                 Global query tier
                       |
                    Grafana

Sharding distributes scrape and ingestion load, but adds partition management and query fan-out. Queries requiring a complete view must reach all relevant shards. Make shard assignment deterministic and observable; prevent target gaps and accidental overlap.

A Prometheus HA pair is different: both replicas scrape the same targets for availability. This duplicates ingestion and requires downstream deduplication when both remote-write to a shared backend.

### Stage C: multi-cluster metrics platform

    EKS cluster A: Prometheus ----    EKS cluster B: Prometheus -----+--> Remote write --> Distributed backend
    EKS cluster C: Prometheus ----/                          |
                                                       Durable storage
                                                             |
                                                    Global query frontend
                                                             |
                                                          Grafana

Local Prometheus isolates scraping from WAN/backend interruptions and supports cluster-level troubleshooting. The central backend enables long retention, cross-cluster queries, tenancy and capacity expansion.

Decide which alerts must continue during a central-backend outage. Critical cluster-local alerts should not depend exclusively on a remote query path.

## 4. Scaling approaches and trade-offs

| Approach | Solves | Costs / limitations |
|---|---|---|
| Vertical scaling | CPU, memory or disk pressure | Finite ceiling; larger failure domain |
| Target sharding | Scrape and ingestion load | Partitioning and query fan-out |
| HA replicas | Prometheus availability | Duplicate scrape/storage unless deduplicated |
| Federation | Hierarchical aggregation and selected metrics | Not a general global TSDB |
| Remote write | Ship samples to another system | Network, queue, retry and backend dependency |
| Thanos | Global query, object-store retention, deduplication | More components and operational surface |
| Grafana Mimir / Cortex | Horizontally scalable multi-tenant backend | Distributed system complexity or managed cost |
| VictoriaMetrics | Scalable storage/querying, single-node and cluster modes | Different operational model; validate compatibility |

### Federation versus remote write

- Federation lets a higher-level Prometheus scrape selected time series from lower-level servers. Use it for selected aggregates or hierarchical views; it is not a substitute for shipping all raw samples to durable global storage.
- Remote write streams samples to a remote-compatible endpoint. It suits long-term retention and global querying, but adds queue, retry, backpressure and network concerns.

Use both only when there is a clear data-flow reason. Avoid duplicating the same full dataset into multiple expensive paths.

## 5. Thanos, Mimir/Cortex and VictoriaMetrics

### Thanos

A common Thanos design pairs Prometheus with a sidecar that exposes local data and uploads TSDB blocks to object storage. Store Gateway serves historical blocks; Query aggregates across sidecars and stores; Compactor compacts blocks and applies retention/downsampling. Receive can accept remote write in some architectures.

Strengths:
- Global query across many Prometheus instances.
- Object-store-backed long-term retention.
- HA replica deduplication at query time.
- Incremental adoption around existing Prometheus deployments.

Operational considerations:
- Object-store access, lifecycle and cost.
- Compactor health and bucket consistency.
- Query fan-out and Store Gateway cache sizing.
- Correct replica-label and deduplication configuration.
- Sidecar upload and local disk retention behavior.

### Grafana Mimir / Cortex

Distributed, multi-tenant Prometheus-compatible backends. Typical designs separate stateless query/API components from distributors, ingesters, query frontends/schedulers and storage/index components. Exact components vary by release.

Strengths:
- Horizontal ingestion and query scaling.
- Tenant isolation and quotas.
- Durable distributed storage.
- Centralized platform for many clusters and teams.

Trade-offs:
- More components and failure modes.
- Coordination/ring membership, replication and zone-awareness.
- Need explicit tenant, cardinality, ingestion and query limits.
- Higher operational complexity if self-managed.

### VictoriaMetrics

Provides single-node and clustered deployment options with Prometheus-compatible ingestion/query interfaces. Evaluate operational simplicity, compression, ingestion/query performance and cost against your workload. Validate PromQL compatibility, rules, tenancy, HA and migration behavior.

**Selection rule:** choose based on operating model and requirements, not benchmark headlines. Load-test realistic labels, query mixes, retention and failure scenarios.

## 6. Remote-write reliability and backpressure

Remote write is not an unlimited buffer. If the destination is slow or unavailable, queues grow and retries occur. Samples can eventually be dropped when queue capacity and WAL retention constraints are exceeded.

Monitor:
- Pending samples and queue capacity.
- Highest sent timestamp versus current time (shipping lag).
- Retries, failed and dropped samples.
- WAL replay duration and disk usage.
- Backend ingestion errors/throttling.
- Network throughput, latency and packet loss.

Relevant Prometheus metrics commonly include:

    prometheus_remote_storage_samples_pending
    rate(prometheus_remote_storage_samples_total[5m])
    rate(prometheus_remote_storage_samples_failed_total[5m])
    prometheus_remote_storage_shards
    prometheus_remote_storage_shards_desired
    prometheus_remote_storage_highest_timestamp_in_seconds

Names can vary by Prometheus version; verify the deployed release's /metrics output.

Mitigations:
1. Fix backend throttling or network faults first.
2. Size queues and shards from measured throughput and latency.
3. Ensure WAL and disk can absorb the expected outage window.
4. Drop unnecessary samples through metric hygiene and relabel policy.
5. Alert on growing lag before queues are exhausted.
6. Test recovery; avoid a retry storm against a recovering backend.

Do not blindly increase queue capacity or shards. More concurrency can increase memory, network and backend pressure.

## 7. Query scalability and recording rules

Expensive queries can overwhelm query capacity even when ingestion is healthy. Common causes include broad selectors, long time ranges, fine query steps, expensive regex matchers, joins, dashboard refresh storms and unbounded ad hoc queries.

Mitigations:
- Use selective label matchers and bounded time ranges.
- Precompute frequent aggregations with recording rules.
- Use query frontend splitting/caching where supported.
- Apply tenant query limits, concurrency limits and timeouts.
- Separate interactive dashboards from expensive analytics where needed.
- Avoid recording every possible aggregation; rules also consume CPU and create series.

Example recording rules:

    groups:
      - name: service-sli
        interval: 30s
        rules:
          - record: service:http_requests:rate5m
            expr: sum by (cluster, namespace, service) (rate(http_requests_total[5m]))
          - record: service:http_5xx_ratio:rate5m
            expr: |
              sum by (cluster, namespace, service) (rate(http_requests_total{status=~"5.."}[5m]))
              /
              clamp_min(sum by (cluster, namespace, service) (rate(http_requests_total[5m])), 1e-9)

Ensure numerator and denominator use matching aggregation dimensions.

## 8. Kubernetes deployment and reliability

For Prometheus on Kubernetes:
- Use StatefulSets or an operator-managed deployment with persistent volumes for server TSDB data.
- Set resource requests based on measured ingestion and query load; avoid arbitrary limits that cause OOM or throttling.
- Spread replicas across nodes and AZs with topology spread constraints and suitable anti-affinity.
- Use PDBs carefully; overly strict PDBs can block node drains and upgrades.
- Ensure PVC topology and storage class behavior support rescheduling.
- Use dedicated node pools only when isolation justifies cost and capacity.
- Protect scrape endpoints and remote-write credentials with network policy, TLS and secret management.
- Monitor the monitoring stack independently, including black-box checks and external alerts.

Local TSDB data is not a shared filesystem. Never mount one TSDB directory read-write into multiple Prometheus replicas. Each replica needs its own data directory and identity.

## 9. Multi-tenancy and governance

Define:
- Tenant identity and how it is derived from trusted cluster/team metadata.
- Allowed labels and enforced external labels.
- Per-tenant ingestion rate, series count, label count/length and query limits.
- Retention tiers and access controls.
- Ownership for metrics, dashboards and alert rules.
- Cardinality budgets and review for new instrumentation.
- Cost allocation based on active series, samples, storage and query usage.

Do not trust arbitrary client-supplied tenant headers from untrusted workloads. Enforce tenant identity at a trusted gateway or ingestion boundary.

## 10. Alerting architecture

Keep critical alert evaluation close to services when remote dependencies could make alerts unavailable. A central Alertmanager tier can group, deduplicate, inhibit and route alerts across clusters, but needs HA and tested notification paths.

Avoid sending every raw alert independently from every HA Prometheus replica. Configure external labels and Alertmanager clustering/deduplication consistently. Test routing, silences, inhibition and receiver delivery during failure drills.

## 11. Troubleshooting playbook

| Symptom | Investigate | First response |
|---|---|---|
| Prometheus OOM | Head series, churn, query load, rule count | Find cardinality/query cause; scale or shard after diagnosis |
| Scrape duration high | Target latency, payload size, concurrency, exporter load | Fix slow exporters; reduce wasteful metrics |
| Samples missing | Target health, scrape errors, relabeling, timestamps | Inspect targets and scrape logs |
| Remote-write lag rising | Pending queue, failures, backend throttling, network | Restore backend throughput; protect WAL/disk |
| Queries slow | Query stats, cardinality, range/step, concurrency | Narrow selectors; record frequent aggregates |
| Disk fills | Retention, WAL, compaction, series growth | Preserve headroom; address retention and ingestion |
| One tenant noisy | Tenant series, ingestion and query usage | Apply quotas and cardinality controls |
| Gaps during outage | WAL retention, queue capacity, outage duration | Establish actual loss window; improve buffering/recovery |

Useful checks (use authorized internal endpoints):

    curl -s http://prometheus:9090/api/v1/targets
    curl -s http://prometheus:9090/api/v1/status/tsdb
    curl -s http://prometheus:9090/api/v1/status/runtimeinfo
    curl -s http://prometheus:9090/api/v1/status/buildinfo
    kubectl top pods -n monitoring
    kubectl get pods,pvc -n monitoring -o wide
    kubectl get events -n monitoring --sort-by=.lastTimestamp

## 12. Example: 50 Kubernetes clusters across multiple regions

A defensible starting point:
1. Run two Prometheus replicas per cluster or bounded shard group for local scrape availability. Each replica has independent persistent storage.
2. Partition targets if one scraper exceeds tested CPU, memory, series or ingestion budgets.
3. Add stable external labels such as cluster, region and environment, plus replica identity. Do not encode ephemeral IDs as labels.
4. Remote-write to a regional or global backend chosen for availability, tenancy, retention and data-residency requirements.
5. Use a global query frontend for cross-cluster dashboards, with limits and caching/splitting where supported.
6. Keep critical SLO alert evaluation local or provide an independent alert path during WAN/backend failures.
7. Use object storage or backend durable storage for long retention; define retention tiers and recovery objectives.
8. Set tenant quotas, cardinality budgets, scrape policy and ownership from day one.
9. Load-test cluster scale-out, target churn, backend outage, backlog recovery, noisy tenants and expensive queries.
10. Operate with SLOs for ingestion freshness, query availability/latency, alert delivery, data completeness and cost.

Cluster count alone does not determine design. Measure active series, samples/sec, churn, query mix, retention, isolation and regional constraints.

## 13. Interview discussion

**How would you scale Prometheus for 1,000 Kubernetes clusters?**

- Clarify whether the need is scrape scale, global query, long retention, HA, tenancy or all of them.
- Estimate active series, samples/sec, churn and query concurrency.
- Keep collection distributed near clusters; don't funnel every scrape through one central Prometheus.
- Use sharding when individual scrapers are overloaded; use HA replicas for availability, not as a substitute for sharding.
- Remote-write to a horizontally scalable backend or use a Thanos-style object-store architecture for global query and retention.
- Preserve local alerting for critical signals and design remote-write outage behavior.
- Apply cardinality governance and tenant/query limits.
- Validate with representative load tests and failure drills.

**Why not run one huge Prometheus?**

Vertical scaling can be the simplest first move, but increases blast radius and does not solve global tenancy, multi-region query or durable long-term storage by itself. Sharding and distributed backends add complexity, so introduce them when measured requirements justify it.

**Federation or Thanos?**

Federation is useful for selected aggregates and hierarchical views. Thanos adds a global query layer, deduplication and object-store-backed historical blocks around Prometheus. They solve different needs.

## 14. Design review checklist

- [ ] Capacity model covers active series, samples/sec, churn and query concurrency.
- [ ] Label policy prohibits unbounded dimensions.
- [ ] Scrape targets are partitioned without gaps or unintended duplication.
- [ ] HA replicas have distinct identity and correct downstream deduplication.
- [ ] Local storage, WAL, retention and recovery are sized and tested.
- [ ] Remote-write lag, failures, dropped samples and disk pressure are alerted.
- [ ] Global query fan-out, caching, limits and tenant isolation are tested.
- [ ] Critical alerts survive central-backend or WAN failure.
- [ ] Multi-AZ placement, PDBs, upgrades and PVC behavior are validated.
- [ ] Retention, data residency, security and cost ownership are explicit.

## Further reading

- [Prometheus documentation](https://prometheus.io/docs/)
- [Prometheus storage](https://prometheus.io/docs/prometheus/latest/storage/)
- [Prometheus remote write tuning](https://prometheus.io/docs/practices/remote_write/)
- [Thanos documentation](https://thanos.io/)
- [Grafana Mimir documentation](https://grafana.com/docs/mimir/latest/)
- [Cortex documentation](https://cortexmetrics.io/docs/)
- [VictoriaMetrics documentation](https://docs.victoriametrics.com/)
