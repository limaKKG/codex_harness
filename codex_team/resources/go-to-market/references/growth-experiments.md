# Growth experiments

Use this when an acquisition, onboarding, retention, pricing or monetization change needs a measured decision.

## Choose what the comparison can answer

Define the population, intervention, comparison and decision before choosing a dashboard metric. Specify the assignment unit, such as person, organization or market, and whether units can influence each other. A user-level experiment can be misleading when a team shares one purchase decision.

Use one primary decision outcome and the guardrails needed for this change. State the denominator and observation window. For example, trial-to-paid conversion among exposed eligible accounts differs from paid accounts divided by all visitors.

When the task asks for causal lift, choose a comparison that supports that claim. Random assignment can help; a credible observational design still needs explicit assumptions and sensitivity checks. Attributed sales and a before/after increase alone do not measure incrementality.

The [Microsoft experiment paper's official abstract](https://www.microsoft.com/en-us/research/publication/a-dirty-dozen-twelve-common-metric-interpretation-pitfalls-in-online-controlled-experiments/) reports recurring metric-interpretation failures in real experiments. The practical checks below should be tailored to the actual design, not applied as a ceremonial checklist.

## Make exposure and measurement inspectable

Keep assignment, eligibility, exposure and outcome records distinguishable. Verify that treatment does not change whether an outcome can be observed. Check unexpected allocation imbalance, duplicates, bots, cross-device identity and missing events when they could explain the result.

For a staged funnel, confirm that cohorts and time windows align across steps. A longer conversion window for one group creates an apparent advantage. Late conversions, cancellations and refunds may materially change the commercial result.

Record the planned duration or information target, the smallest effect worth acting on and the analysis approach. Use a valid sequential method if decisions will be made during collection; repeatedly checking a conventional fixed-horizon significance test does not preserve its original error rate. Report multiplicity when many variants, segments or outcomes were searched.

If the available traffic cannot resolve the commercial question, say so. Interviews, usability sessions and small operational pilots can improve the next hypothesis, but cannot supply a precise population conversion effect.

## Run and interpret within the authorized scope

Reuse the existing assignment and analytics system when its behavior is understood. Before recommending another experimentation product, identify the missing capability and what evidence the tool would add. A local analysis of supplied data needs no campaign launch.

Separate the result from explanations. Examine whether customer mix, seasonality, exposure changes or measurement defects could produce the movement. Check retention and contribution where a short-term conversion win could damage the actual objective.

Return the estimated effect and uncertainty, instrument validity, cohort/window, observed guardrails, incurred cost if any and the decision supported by those facts. Preserve unsuccessful variants and deviations from the plan.

Evidence that a campaign draft exists, events fire or a model predicts growth does not establish that the experiment ran or improved the business. Label prepared, launched, observed and interpreted stages accurately. External publication, outreach and spending require the applicable user authorization.

## Fillable design and review

| Stage | Record |
| --- | --- |
| Design | [Decision and action threshold, hypothesis, eligible population, assignment unit, comparison and exposure, outcome and denominator, window, guardrails, sample or information target, analysis, stop rule, owner] |
| Instrument check | [Assignment and exposure totals, missing or duplicated events, eligibility checks, consistent time windows, evidence references] |
| Review | [Actual dates and sample, effect and uncertainty, deviations, guardrails and cost, alternative explanations, inference limit, decision and review trigger] |
