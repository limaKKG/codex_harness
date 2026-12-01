---
name: ml-systems
description: Diagnose and improve ML training throughput, memory use, inference serving, model packaging and reproducible pipelines. Use for ML runtime and delivery work, not merely because an application calls a model API.
---

# ML systems

Use the existing framework, hardware and experiment records. Keep implementation with the native builder and exact-result verification with the reviewer. When a controlled experiment must settle a hypothesis, use the scientist through research-lab; domain work does not require another controller or tracking service.

## Establish a comparable workload

Record the task quality requirement, runtime budget, model and data revisions, environment, hardware, precision and relevant parallel layout. Identify whether the bottleneck concerns training, offline batch inference or a live serving path. Their throughput and latency measures are not interchangeable.

Preserve a useful baseline before optimizing. For a proposed change, state the measurement that would justify it and what quality or failure constraint must continue to hold. A missing dependency or unavailable device is an environment limitation, not evidence that a modeling approach failed.

Read only the reference needed for the assigned work:

- [Training diagnostics](references/training-diagnostics.md) covers data loading, step time, memory pressure and numerical behavior.
- [Serving](references/serving.md) covers representative requests, arrival/concurrency settings, streaming metrics, caches and failure accounting.
- [Reproducibility](references/reproducibility.md) covers data/model lineage, pipeline replay and optional DVC/MLflow integration.

## Optimize the measured bottleneck

Collect a bounded representative profile before changing architecture or infrastructure. Separate data preparation, transfer, compute and waiting where the runtime exposes them. Distinguish memory needed for training state from activations, and model weights from serving caches. An out-of-memory event alone does not identify which component dominates.

Change one material factor at a time when practical, then compare the same workload. Precision, quantization, packing, parallelism and batching can change quality or behavior as well as resource use. Recheck the task contract after each consequential change; faster execution of the wrong computation is not an improvement.

For serving, report latency distributions, throughput and failures together. [vLLM documents different measurement points](https://docs.vllm.ai/en/stable/benchmarking/cli/) for client latency, queueing and server timing. Record formulas and workload conditions rather than assuming a shared metric name makes two tools comparable.

## Preserve the result and its limits

Save raw results, commands/configuration, model/preprocessing identity and artifact locations with the exact code revision. Verify that the saved model reloads with its tokenizer, adapter and preprocessing and satisfies a representative inference contract.

Reuse existing pipeline and tracking tools when they add needed data or artifact lineage. Link their IDs to the native task and experiment; do not create competing truth stores. A cache hit or tracking record is not proof of a new independent execution.

Deliver the baseline/candidate comparison, quality check, resource measurements, failure counts and reproduction status. Distinguish executed work, reused outputs, source review and unavailable checks. Tool recipes remain within the user's authorized compute, deployment and persistence scope.
