# Serving performance

Use this for an existing inference endpoint or an authorized serving comparison. Preserve a representative workload before tuning: input/output length distributions, modalities, arrival rate, concurrency, batching, streaming, decoding and stop behavior. Record model/tokenizer revisions, hardware, precision, parallel layout and server/client versions.

## Measure the user-visible contract

Separate startup/warmup, cold-cache and warm-cache measurements. Record prefix-cache state and whether it was reset between runs. Keep latency distributions and throughput with error, timeout, cancellation and rejected-request counts; a result based only on successful requests can hide overload.

Measure the relevant request population and duration. Compare p50/p95/p99 or other agreed quantiles only with sufficient samples and identical definitions. Distinguish open arrival-rate load from concurrency-limited traffic; they stress queueing differently. Check output correctness after quantization, batching or caching changes.

[vLLM's benchmark documentation](https://docs.vllm.ai/en/stable/benchmarking/cli/) defines client TTFT as time to first streamed output, ITL as gaps between streamed outputs, and TPOT as per-request decoding time divided by output tokens after the first. With speculative decoding, one output chunk can contain multiple tokens; ITL then differs from TPOT. Preserve these definitions when interpreting exported metrics.

Do not infer server compute latency from a client measurement alone. Queueing, tokenization, preprocessing, detokenization and transport can contribute. Diagnostic server-side instrumentation may add overhead, so record it and separate those runs from headline comparisons.

## Optional vLLM recipe

Use vLLM's tools when the target service already uses vLLM or the authorized task specifically evaluates it.

1. Inspect the installed serve/benchmark CLI and supported hardware/model path. Prepare the exact workload and a bounded load duration.
2. Save server configuration, cache/warmup policy and client parameters. Run baseline and candidate under comparable resource conditions.
3. Retain detailed request results, latency/throughput summaries and failures. Check the inference contract on representative outputs.
4. Explain the measured bottleneck and quality/resource tradeoff before changing concurrency, batching, precision or parallelism again.

The documentation positions these benchmarks mainly for feature and regression work and points to GuideLLM for production benchmarking. Treat that as a follow-up candidate: inspect its current capabilities and fit before adopting it. A synthetic benchmark does not establish performance on the user's traffic.

vLLM's repository is Apache-2.0; model licenses and hardware availability are separate. Do not install a server, allocate paid GPUs or expose an endpoint merely to inspect saved results. Production mutations follow the authorized delivery plan.
