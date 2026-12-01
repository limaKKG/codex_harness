# HFT and market microstructure

Load this for queue-sensitive execution, order-book research, market making or latency-dependent strategy behavior.

## Model the observation and order path

Identify the venue's message schema, sequence numbers, snapshot/incremental rules, order priority, tick/lot sizes and instrument lifecycle. Distinguish market-by-price data from market-by-order data. A price-level feed usually cannot reveal an individual order's actual queue position.

Keep exchange event time, raw local receipt, parser/object initialization, decision, send and response times distinct. Record clock synchronization uncertainty and timestamp resolution. Investigate negative delays or sequence inversions rather than silently clamping them. [NautilusTrader's timestamp semantics](https://nautilustrader.io/docs/latest/concepts/data/) illustrate why initialization time is not universally receipt time.

Separate feed latency, order-entry latency and response latency. Model distributions, bursts and asymmetry when material. If telemetry is absent, use explicit sensitivity ranges; a chosen constant is an assumption, not a measurement.

Reconstruct the book according to message-group boundaries. Define behavior for gaps, duplicates, stale data and reconnect snapshots. Model order states and acknowledgements so a cancellation request does not instantly erase an order that can still fill.

## Optional historical-replay recipe

Use [hftbacktest](https://github.com/nkaz001/hftbacktest) when full tick/book data, queue estimates and feed/order delays match the research question. The [inspected license](https://github.com/nkaz001/hftbacktest/blob/5f3ec40b2afb764e0fea112f941ed85523ef4e88/LICENSE) is MIT; market-data rights remain separate.

Preconditions: pin the engine and schema; establish data quality, venue rules, fee/rebate basis, tick/lot sizes and latency inputs. The current README advertises L2 and L3 support, while an older sentence in the fill docs says MBP only. Confirm the selected version's capability instead of combining incompatible examples.

Actions: replay a small known sequence, configure the applicable queue and exchange model, then compare the strategy over a range of queue and latency assumptions. Inspect partial fills, cancel/fill races, inventory and the reconciliation from fills to cash.

Evidence: preserve the raw event slice, configuration, expected sequence, observed order/fill log and sensitivity results. Useful cases include a passive order that never reaches the front and an order that fills while cancellation is in flight, according to the modeled venue rules.

Limits: the [Order Fill documentation](https://hftbacktest.readthedocs.io/en/latest/order_fill.html) states that replay cannot change subsequent market data or model its own market impact. Liquidity-taking fills can be unrealistic even with partial fills enabled. Repeated consumption and large orders require particular scrutiny. No queue model converts an inferred position into an observed one.

The [latency documentation](https://hftbacktest.readthedocs.io/en/latest/latency_models.html) distinguishes the three delay stages. Use supplied traces or offline scenarios; its suggestion to collect latency by submitting orders is not part of this research recipe.

## Interactive simulation and performance

When the question requires agents to react to the researcher's orders, historical replay may be the wrong experiment. [ABIDES](https://arxiv.org/abs/1904.12066) offers an agent-based method for controlled market-impact and latency interventions. Treat it as an optional research route requiring population calibration, reproducible seeds and an inspected implementation. The JPM public repository was archived when checked on 2026-12-01; verify lineage, maintenance and license before choosing an executable version. Nonarchived status alone does not establish maintenance or realism.

For general latency diagnosis, use the installed platform-engineering skill by name when available. Specify the full path and offered load; capture tail distributions, drops and backpressure. A faster parser microbenchmark does not establish lower decision-to-ack latency.

[HdrHistogram](https://github.com/HdrHistogram/HdrHistogram) can retain latency distributions, but coordinated-omission correction depends on an explicit expected arrival interval. Keep raw and corrected interpretations distinct. Its [inspected root license](https://github.com/HdrHistogram/HdrHistogram/blob/de84b0a7de2378abfc405da503bf4898e84ea98e/LICENSE.txt) provides public-domain/CC0 text and an optional BSD-2-Clause license; language ports need their own checks.

Report the execution assumptions that dominate the result, the data/calibration gaps and the strongest adverse scenario. Offline replay or synthetic agent profits do not establish a deployable live edge.

## Requested rollout handoff

Apply this section only when paper or live rollout readiness is requested. For the proposed scope, map each agreed control to its configuration, trigger response and observed evidence:

- Position/exposure, order size or rate, and loss controls, with measurement windows and limits chosen for the task.
- Stale-data and disconnect behavior, including what happens to new submissions and existing orders when cancellation cannot be confirmed.
- Verified shutdown behavior: stopped submissions, disposition of outstanding orders and residual positions, and the condition for resuming.
- Reconciliation of cash, positions and order states against authoritative records, including fills, fees and unresolved discrepancies.

Use authorized failure scenarios or supplied run evidence and identify whether observations came from mocks, replay, paper or live operation. A configuration value alone does not demonstrate enforcement. Missing evidence remains a handoff requirement even when the current rollout is rejected.

The [NautilusTrader execution guide](https://nautilustrader.io/docs/latest/concepts/execution/) describes risk checks, execution routing and reconciliation. Verify the selected release and adapter instead of inferring that an engine name covers every requested control. This assessment grants no authority to connect accounts, submit orders or change controls.
