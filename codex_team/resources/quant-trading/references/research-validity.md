# Quantitative research validity

Load this for data splitting, strategy selection, reproducibility or choosing a general event-driven research engine.

## Preserve the information boundary

For each feature, identify the earliest time it could be used. Event time can precede publication, network receipt or normalization. Fundamentals may be restated; index membership and delisted assets can create survivorship bias. Preserve the relevant historical version rather than using today's cleaned table as though it had always existed.

Fit preprocessing, feature selection and model parameters inside the training boundary. Where labels or positions span intervals, prevent information overlap across training and evaluation. Use gaps, purging or an appropriate split design based on the actual label/holding horizon; a fixed ceremonial embargo is not a substitute for inspecting overlap.

Use chronological evaluation that represents the intended deployment decision. Keep a final evaluation isolated from development and disclose any reuse. With nonstationary data, report which periods and market regimes are represented and which are not.

## Track the search, not just the winner

Record the economically motivated question, variant configuration, input identity, result, failure and selection decision. Include abandoned approaches that informed later choices. Adaptive searches need their procedure documented; do not pretend dependent iterations are independent trials.

[The Probability of Backtest Overfitting](https://davidhbailey.com/dhbpapers/backtest-prob.pdf) describes a diagnostic of a strategy-selection process and warns that it cannot correct unavailable-at-decision data, wrong costs or unseen regimes. Its authors also warn against optimizing the diagnostic itself.

[The Deflated Sharpe Ratio](https://davidhbailey.com/dhbpapers/deflated-sharpe.pdf) incorporates selection and return-distribution information. Use such diagnostics only when trial history and their statistical assumptions are supportable. Inspect original equations and a validated implementation before calculating; an extracted PDF formula or remembered approximation is insufficient.

No single return, Sharpe, p-value or PBO threshold is a universal acceptance contract. Select metrics and uncertainty estimates appropriate to the mechanism, dependence structure, turnover and decision. Report cost and capacity sensitivity alongside statistical evidence.

## Optional event-driven recipe

Consider [NautilusTrader](https://github.com/nautechsystems/nautilus_trader) for multi-instrument event-driven research when its data, venue and execution models fit. First inspect the installed version and adapters; choose an offline environment without configuring live accounts.

Normalize a small data sample, load it into the research catalog or engine, configure explicit instrument and venue assumptions, then replay a hand-auditable scenario before a larger experiment. Preserve data/code/config identifiers and order/fill/account logs.

The [data documentation](https://nautilustrader.io/docs/latest/concepts/data/) defines ts_event as event time and ts_init as object initialization time; ts_init is not invariably raw receipt time. Backtests order by ts_init. A difference between timestamps is a latency estimate only when the clocks and semantics justify it. Preserve raw timestamps if normalization adds another stage.

The [inspected license](https://github.com/nautechsystems/nautilus_trader/blob/0bc0c210c0f581e79ceedd51b76b64004f85db27/LICENSE) is LGPL-3.0. Review the selected release and linking/distribution obligations if shipping an integration; adapters and data services have separate terms.

## Evidence that resolves the research question

Reconcile the result from trades/fills, fees, positions and cash. A negative-control or perturbed-input experiment is useful when it can expose a suspected leak or simulator advantage. Explain why each check discriminates between the competing explanations.

Give the verifier the candidate revision, raw inputs, configuration and reproduction command. Reproducing the same metric establishes repeatability; a separate audit of data availability and execution assumptions establishes different evidence. Preserve both, including failed comparisons and unsupported stages.
