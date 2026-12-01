# Observability and latency

Load this reference when the task requires operational evidence or a performance claim. Prefer the project's current telemetry backend and workload driver.

## Follow one signal end to end

Choose a known request, job or controlled failure with an identifiable service instance and revision. Trace the measurement from application instrumentation through collection, processing and export to the queried backend. Confirm which attributes distinguish environment, version and operation. Check that the selected time window contains the event.

A healthy collector does not establish that the intended telemetry arrived. Sampling, filters, aggregation, buffering or export errors can hide the relevant events. Inspect the path that carries the required signal before adding another dashboard or agent. Keep secrets and sensitive payloads out of evidence.

## OpenTelemetry Collector recipe

**Fit.** Use when the project already uses a Collector, or the requested instrumentation work calls for one. Determine the installed distribution and available components rather than assuming every receiver or exporter is present.

**Prepare and act.** Read the effective configuration, including merged files and environment expansion. Use the supported command `otelcol validate --config=CONFIG_PATH` with the actual binary. Then check enablement: a component declared in receivers, processors, exporters or extensions is inactive until included under the service configuration. Processor ordering matters. The [official configuration reference](https://opentelemetry.io/docs/collector/configuration/) defines these rules.

Emit a known signal and inspect its arrival in the real destination. Where authentication changes, exercise that configured path; a local debug export does not prove the remote authenticated export works. Preserve the project's intended listener exposure.

**Evidence and limits.** Record the binary/config identity, enabled pipeline, source event, observed destination and any loss or delay relevant to the task. Config validation establishes structure, not end-to-end delivery. Collector source is [Apache-2.0-licensed](https://github.com/open-telemetry/opentelemetry-collector/blob/9e5d9a316b2ecb16d4f60691df8e08d9965696d7/LICENSE); the linked documentation is CC BY 4.0. Additional components and backends need their own compatibility and terms checked.

## Measure the requested interval

Define the start and end events before collecting data. Server processing time, client-observed latency, queue residence, acknowledgement and durable completion are different intervals. A fast acknowledgement may precede the requested outcome. For local elapsed time use a monotonic clock; cross-machine timestamps need a stated synchronization method and uncertainty.

Record workload inputs, request sizes, concurrency or arrival schedule, duration, warmup, cache state, dependency state, hardware/runtime identity and source revision. Keep baseline and candidate conditions comparable. Separate offered load, completed throughput, errors and timeouts. A client that waits for each response slows its offered load when the service slows; report that behavior rather than presenting the remaining successful requests as representative of a fixed arrival rate.

Report the latency distribution relevant to the objective, including tail percentiles and sample count. Do not average percentiles from separate groups as if that were the combined distribution. Keep timed-out and failed work visible. Use repeated comparable runs when noise could reverse the conclusion; report uncertainty instead of selecting the most favorable sample.

Inspect whether the bottleneck moved into a queue, dependency, garbage collection, synchronization or the load generator. A warm local fixture cannot establish remote or production latency. Synthetic traffic can exercise controlled conditions while missing real state and traffic patterns, as discussed in the [Google SRE canary chapter](https://sre.google/workbook/canarying-releases/).

## Interpret the result

Tie a performance claim to its measured interval, workload and environment. State which requirement passed or failed and which operating regimes remain unmeasured. Use `project-verification` to preserve commands, raw results and revision identity rather than creating a separate measurement ledger.

For trading-specific event clocks, market data or order-execution semantics, consult `quant-trading` only when that domain is actually in scope. This reference supplies general runtime measurement; it does not set a trading latency budget or imply exchange connectivity. No particular load-testing framework, kernel tuning or hardware purchase is required.
