# Observability architecture: metrics, logs, traces and Datadog

## Reference pipeline

```mermaid
flowchart LR
  APP[Applications / SDKs] --> OTEL[OpenTelemetry SDKs]
  NODE[Node / host agents] --> COL[OpenTelemetry Collector]
  OTEL --> COL
  COL --> PROC[Batch / filter / redact / enrich / sample]
  PROC --> MET[Metrics: Prometheus / Datadog]
  PROC --> LOG[Logs: Loki / OpenSearch / Datadog]
  PROC --> TRACE[Traces: Tempo / Jaeger / Datadog]
  MET --> DASH[Dashboards and SLOs]
  LOG --> DASH
  TRACE --> DASH
  DASH --> ALERT[Alert routing / incident platform]
```

The Collector is a processing/routing layer, not a substitute for instrumentation or ownership. Design for collector availability, queueing, backpressure, memory limits, retry behavior and telemetry-loss visibility.

## Instrumentation standards

Every service should expose stable service name, version, environment, region and owner; request count, error count and duration; dependency spans and trace context; structured logs with timestamp, severity, trace/span ID and request ID; runtime/resource metrics; and deployment markers.

Never use unbounded values (user IDs, request IDs, raw URLs, email addresses) as metric labels. Keep high-cardinality context in logs/traces with appropriate privacy controls.

## Metrics concepts

- Prometheus generally scrapes targets; exporters expose metrics endpoints.
- Histograms support aggregatable latency distributions and quantiles estimated from buckets.
- Summary quantiles are computed client-side and generally cannot be aggregated across instances like histogram buckets.
- `rate()` estimates per-second counter increase; use it on counters, not gauges.
- Recording rules precompute expensive expressions.
- Alert rules need meaningful thresholds and labels for routing/runbooks.

## RED and USE

**RED** (request-driven services): Rate, Errors, Duration.

**USE** (resources): Utilization, Saturation, Errors.

Use RED for user-facing service health and USE for resources that constrain it.

## Datadog mapping

Map open-source experience to Datadog concepts: infrastructure integrations, APM traces/service map, log ingestion/pipelines/facets, monitors, synthetics, real-user monitoring, service catalog and dashboards.

A tool migration does not automatically improve observability. Preserve SLO definitions, alert semantics, ownership, runbooks, retention and access controls.

## Alert design

Page only when human action is needed now to reduce or understand user impact. Alerts should say what is broken, who is affected, SLO/burn context, diagnostic links, owner, runbook and recent change context.

## Sampling and cost

Choose head or tail sampling based on diagnostic goals. Tail sampling can preserve errors/slow traces but needs state and memory in the collector tier. Sampling must not silently remove the only evidence of critical events. Set log retention tiers, redact before export and measure telemetry pipeline health.

## Interview prompts

1. Why might Prometheus show a target down?
2. Why is p99 latency useful compared with average?
3. How do you avoid cardinality explosions?
4. How do you correlate logs and traces?
5. What if the telemetry platform itself is down?
6. How would you migrate to Datadog without losing alert behavior?

## References

- [OpenTelemetry](https://opentelemetry.io/docs/)
- [Prometheus](https://prometheus.io/docs/introduction/overview/)
- [Google SRE Workbook: Alerting on SLOs](https://sre.google/workbook/alerting-on-slos/)
- [Datadog documentation](https://docs.datadoghq.com/)
