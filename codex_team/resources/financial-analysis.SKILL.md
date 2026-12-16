---
name: financial-analysis
description: Build or audit operating forecasts, unit economics, valuations and financial-risk models from business or market data. Use when financial definitions, reconciliation, scenarios and model assumptions determine the decision.
---

# Financial analysis

Produce an editable model whose important conclusions can be traced to source facts and explicit assumptions. Define the decision, entity, currency, horizon, measurement basis and as-of date before calculating a headline figure. Reuse the project's existing files and analysis environment.

## Establish comparable inputs

Preserve original data and identify each source's period, units, publication or filing date and relevant revisions. Normalize gross versus net amounts, currencies and period lengths before combining them. Separate reported facts, derived values and assumptions; missing values are not automatically zeros.

Reconcile transformed totals to the source records. Resolve duplicates, restatements and conflicting definitions explicitly. When a residual cannot be explained, keep it visible and assess whether it changes the decision. Public filing aggregates can omit important context: the [SEC API documentation](https://www.sec.gov/edgar/sec-api-documentation) describes differences in fiscal periods and coverage of standard taxonomy facts.

## Choose the model that fits the question

Use `management-accounting` for draft books, ledger reconciliation or historical product profit. When actuals feed the model, retain their close status, cost definitions and material exceptions.

For pricing, acquisition, retention, cash planning or an operating forecast, read [Unit economics and cash](references/unit-economics.md). Define the unit and cohort, connect adoption to delivery and acquisition costs, and distinguish revenue, profit and cash. Avoid extrapolating a short customer history into a precise lifetime value.

When onboarding or delivery limits forecast volume, read [Capacity and break-even](references/capacity-forecast.md). Compare paid exposure in the period with the capacity ceiling and calculate which assumption could close the gap.

For instrument valuation, discounting, curves or financial-risk estimates, read [Valuation and risk](references/valuation-risk.md). Establish conventions and input calibration before selecting a library. A derivatives engine adds little to an ordinary operating budget.

Use the simplest transparent representation that answers the question. An editable spreadsheet often suffices; a reproducible local calculation may be better for large data or repeated scenarios. Keep formulas and transformations inspectable rather than pasting unexplained final numbers.

## Challenge the decision, then deliver

Vary the assumptions that could reverse the recommendation. Include an adverse case relevant to the business, and distinguish an estimated scenario from an observed result. Examine sensitivity to period alignment, incomplete costs, cohort maturity or calibration where those uncertainties matter.

Reproduce key figures independently and check appropriate accounting or mathematical identities. Check the delivered artifact itself, including formulas and recalculation when applicable. File creation and a plausible chart are not evidence that the model reconciles.

Deliver the source and assumption ledger, reconciliations, base and alternative scenarios, decision implications and material limits. Record which data and calculations were actually checked. Optional public-data connectors or valuation libraries must fit a specific need; their software licenses do not grant rights to the underlying data. This analytical workflow does not itself authorize payments, account changes, filings or trades.
