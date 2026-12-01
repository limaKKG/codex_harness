---
name: quant-trading
description: Research and evaluate quantitative trading strategies, backtests and execution models, including market microstructure and HFT. Use when decision-time data, costs, selection bias or execution assumptions determine research validity.
---

# Quantitative trading

Build a reproducible research result tied to a plausible mechanism, a defined market and observable evidence. Reuse the existing scientist, researcher and verifier remits when assigned. A strategy example, repository popularity or profitable simulation is not evidence of a durable trading edge.

## Freeze the question and data contract

State the hypothesis, benchmark, instrument universe, horizon and decision criterion before expanding the search. Record every meaningful variant and failed result in a trial ledger; retain how the final candidate was selected. A new search on reused evaluation data is another selection step.

Specify data identity, venue, coverage, adjustment conventions, units and the time each observation became available. Distinguish event time from receive, initialization and publication time. Check gaps, duplicate events, survivorship and revisions where they could affect the strategy. Preserve exact discrete prices and quantities.

Read [Research validity](references/research-validity.md) for time-dependent evaluation, selection diagnostics and event-driven tool choices. Keep features, fitting, calibration and evaluation separate. A chronological split alone does not prevent leakage through overlapping labels, preprocessing or repeated tuning on the holdout.

## Separate signal from execution

Model the costs that can consume the hypothesized effect: fees, spread, slippage, financing, borrow and capacity or impact. Match execution resolution to the question; coarse bars cannot establish queue-sensitive fills.

For market making, order-book replay or subsecond execution, load [HFT and microstructure](references/hft.md). Specify observation and order delays, queue/fill assumptions, book reconstruction and cancellation behavior. Use supplied telemetry when available and sensitivity ranges when parameters are unknown.

Select an optional engine only after defining the required behavior. Reuse an existing project environment where possible; pin engine, data and configuration versions. Offline analysis does not authorize connecting accounts or submitting orders, including nominally unexecutable orders suggested by some documentation.

## Challenge and report the candidate

Compare against a fixed baseline under the same data and costs. Preserve uncertainty, adverse regimes and sensitivity to material execution assumptions. Inspect whether a better score came from a model change, a data change or a more favorable simulator.

Reconcile positions, cash, fees and fills. Use small hand-auditable scenarios for causal ordering and execution mechanics, then independently reproduce key results on the sealed candidate. Selection diagnostics can assess a recorded search process; they do not repair an incorrect backtest.

When paper or live rollout readiness is requested, require explicit position, order and loss controls; stale-data and disconnect behavior; verified shutdown; and cash, position and order reconciliation evidence. Record the agreed limits, trigger response, tested environment and observed artifacts. Use the [rollout handoff](references/hft.md#requested-rollout-handoff) for details. List missing evidence even if rollout is already rejected. A readiness assessment does not authorize trading or establish that a named engine supplies these controls.

Deliver the question, source-backed rationale, dataset and code/config identities, trial history, executed comparisons, measured results and failure limits. Distinguish a working simulator, a historically calibrated execution model and any separately authorized paper or live evaluation. If required data or calibration is missing, return the supported conclusion and a bounded next experiment rather than a claim of tradable performance.
