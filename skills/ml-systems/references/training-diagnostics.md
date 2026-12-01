# Training diagnostics

Use this when training is slow, unstable or out of memory. First reproduce the relevant symptom on a bounded representative workload. A small average example may miss the long-sequence or large-image tail that causes the production failure.

## Locate time and memory

Record effective batch size, sequence/image size distribution, accumulation, dtype, device layout and checkpointing. Collect data-loading time, transfer time where exposed, step time, utilization and peak memory. Separate startup, compilation and warmup from steady-state measurements.

If the accelerator waits on input, inspect decoding, augmentation, storage, worker configuration and transfer before changing the model. If compute dominates, inspect the actual expensive operators and shapes. For memory pressure, distinguish model parameters, gradients/optimizer state, activations and temporary buffers; batch/sequence reductions, adapters or checkpointing address different components.

Check finite losses, gradient behavior and effective optimization settings before treating divergence as a capacity problem. Verify a representative batch and the model's evaluation mode. If an apparently easy tiny-batch probe cannot fit, investigate data targets, loss and optimizer behavior before launching a larger search.

## Compare one justified change

Use the installed framework's profiler or runtime metrics and the project's normal launch path. Avoid replacing a training framework solely to obtain a profile. State whether timing includes data preparation, synchronization and checkpoint writes. GPU work may be asynchronous; use a measurement method that observes completed work.

Choose an optimization from the demonstrated bottleneck. Reducing precision, packing examples, accumulating gradients or distributing computation can change numerical and training semantics. Compare held-out task quality and failure behavior with the baseline, not just steps per second.

For language-model adaptation, use the nlp-engineering adaptation reference when tokenization, packing or loss masks may be involved. The [TRL SFT documentation](https://huggingface.co/docs/trl/en/sft_trainer) describes concrete supervision and adapter contracts, but its examples do not establish that a setting fits every model or device.

Preserve hardware, environment, data/model revisions, configuration, warmup policy, raw timings and peak-memory readings. Report medians and relevant variation rather than a single best iteration. An estimate of full-run cost must remain labeled as an estimate until executed.

When the decision requires controlled experiments, hand the bounded hypothesis, baseline, quality target and resource stop condition to research-lab. Reuse its native scientist and experiment records. This reference adds diagnostic method, not a new job engine.
