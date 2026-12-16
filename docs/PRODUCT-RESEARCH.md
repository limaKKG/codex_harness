# Product decisions and accounting

Start a fresh trusted session in an installed project. Use `$product-team` in Codex or `/product-team` in Claude Code. Give the team the decision, time horizon, evidence it may use, and limits on spend or external contact.

> $product-team Should we build a scheduling add-on for independent workshops? Size the market and compare competitors. Use the interview notes and cancellations to challenge the feature. Calculate unit economics at our onboarding limit. Recommend a pilot, rollout or stop, and state what would change your mind.

The coordinator can split this into parallel market, customer and economics tasks. Give each a descriptive title. Have a separate reviewer challenge the strongest assumption and recompute the decision threshold. Use the [consultation](../skills/product-team/references/consultation.md) if the disagreement could change the decision. Record dissent, evidence gaps and the next check. Without direct evidence, label user needs as hypotheses and propose a study. Do not invent interviews or contact anyone without authorization.

## Choose a method by the decision

| Question | Assigned skill and evidence |
| --- | --- |
| Who could actually buy, and what would they replace? | [Market research](../skills/market-research/SKILL.md) reconciles buyer counts, eligibility, overlap and constrained reach. Compare a consistent workload including switching cost and doing nothing. |
| Is the feature needed and worth funding? | [Product discovery](../skills/product-discovery/SKILL.md) separates requests from observed problems. Use [fieldwork](../skills/product-discovery/references/user-fieldwork.md) for recruitment, recent incidents and a delivery brief, then the [investment memo](../skills/product-discovery/references/investment-decision.md) for opportunity cost, options, hurdle and stop rule. |
| Should we expand this segment? | [Go to market](../skills/go-to-market/references/product-market-fit.md) compares mature cohorts, response coverage, actual retention and commercial commitment. Include churned customers and check sample bias. |
| Can growth cover the costs? | [Financial analysis](../skills/financial-analysis/references/capacity-forecast.md) uses paid unit-months, capacity, departures and a break-even price. Separate the exit run rate from what customers paid during the period. |
| Why do our actual results differ from the plan? | [Management accounting](../skills/management-accounting/SKILL.md) checks normalized records, cutoff, shared costs and the link back to the ledger. Record open differences, their owners and required follow-up. |

Preview the [selection rules and overrides](CAPABILITIES.md#automatic-selection) from the installed project.

```bash
./.codex-team/bin/team capabilities --for "Compare competitors and validate the product idea" --json
./.codex-team/bin/team capabilities --for "Prepare a P&L forecast" --json
./.codex-team/bin/team capabilities --for "Reconcile payouts for May" --json
```

These select market research with discovery, financial analysis, and management accounting respectively. No extra role, hosted service or model change is required.

## Recalculate locally

Use Python 3.11+ and your own validated JSON inputs. The linked guides specify the fields, precision and scope. From the project root use `.claude/skills` for Claude Code or `.agents/skills` for Codex.

```bash
skills=.agents/skills
python3 "$skills/financial-analysis/scripts/capacity_forecast.py" forecast.json
python3 "$skills/management-accounting/scripts/accounting.py" reconcile settlements.json
python3 "$skills/management-accounting/scripts/accounting.py" actuals ledger.json
```

The [reconciliation guide](../skills/management-accounting/references/bookkeeping-reconciliation.md) shows why equal totals can hide duplicate or missing IDs. Inspect the JSON status even when the process succeeds. The [profitability guide](../skills/management-accounting/references/product-profitability.md) shows product and unallocated costs. The tools calculate from supplied records. They cannot establish completeness or approve a close. Keep sensitive exports local. No postings, payments or filings are performed.

## Development benchmark, 16 December 2026

**One additional item out of 36, entirely from naming a follow-up owner.** Both versions got the numerical results and all four critical controls right. The candidate runs were slower. This packet provides little separation between the two systems.

| Installation | Kiln investment /12 | Customer evidence /12 | June close /12 | Total /36 | Session seconds |
| --- | ---: | ---: | ---: | ---: | ---: |
| v0.6.1 run 1 (D) | 12 | 12 | 11 | 35 | 59.0 |
| v0.6.1 run 2 (C) | 12 | 12 | 11 | 35 | 58.1 |
| Candidate run 1 (A) | 12 | 12 | 12 | 36 | 78.8 |
| Candidate run 2 (B) | 12 | 12 | 12 | 36 | 69.1 |
| Baseline mean | 12 | 12 | 11 | 35 | 58.55 |
| Candidate mean | 12 | 12 | 12 | 36 | 73.95 |

The mean difference was +1 item and +15.4 seconds using the displayed session times. A and B explicitly assigned finance to trace two offsetting settlement differences. C and D prescribed corrective checks without an explicit owner. Accepting the memo recipient as an implicit assignee would give all four 36/36.

**Protocol.** An independent agent wrote three fictional cases and froze 12 binary criteria per case before generation. Two fresh GPT-6.2 Sol medium sessions per arm each answered all three cases, with the same evidence, no outside research and a 400-word limit per memo. No low-score retries, incomplete runs or word-limit failures. The rubric author (GPT-6.3 Astra xhigh) scored randomly labeled answers without the mapping. Critical decisions covered withholding full rollout, recognizing survivor bias, identifying both settlement differences and withholding sign-off. Times use host task start and completion events, excluding installation, planning and grading. Seeds and monetary cost were unavailable. Files and individual responses stayed local.

**What changed.** The [baseline](https://github.com/limaKKG/codex_harness/tree/390f3079ce430aa62c2892572bb64d22900d3e91) used its existing coordinator guidance for model-selected methods. The candidate used a disposable Codex installation assembled from five reviewed changes and the actual native plan for each case title. The following assignments and all 20 installed files for these methods were checked again at `b64685af0112c04c25c92a3160ef2c80fe99d3bc` before the release documentation and version bump.

| Case | Baseline methods in both runs | Candidate methods in both runs |
| --- | --- | --- |
| Kiln investment | Go to market, financial analysis | Financial analysis, market research, product discovery |
| Segment fit and field study | Product discovery | Go to market, product discovery |
| June close | Financial analysis | Management accounting |

**Limits.** Routing was refined after inspecting titles and before candidate answers, including fit and investment wording. Later break-even and bilingual wording adjustments preserved these assignments. This is a development comparison of guidance plus selection. It cannot isolate either change or estimate performance on unseen briefs. The sessions measured answers from a product worker, excluding full-team delegation, live customer research, Claude model behavior and real accounting data. Two sessions per arm, one grader and near-perfect baseline scores limit inference. A future holdout should include incomplete records, ambiguous customer evidence, conflicting sources and constrained delivery, with graders independent of case design.

**Routing checks.** All 36 curated English and Russian development prompts matched the intended set across the five business skills, including 12 expected to select none of those five. These checks cover known phrases and exclusions. They do not measure other domains or general language accuracy. The baseline had no comparable deterministic selector. A reviewer then found eight additional misses involving Russian market research, competitor pricing and identification, bank reconciliation, dashboard work and an explicit exclusion. All eight were corrected and rechecked separately. They illustrate the limits of the original set.

| Local evidence | SHA-256 |
| --- | --- |
| Fictional case packet | `29be529358c748fb65a55147d53ccf2c6477a62b2bf0b02df6d60b41a7a4c2ba` |
| Prewritten scoring rules | `9d66eb42accc0dd92d252804bba86b0781eb97c059f541e8aed92ab40e267ed1` |
| Routing examples | `911629ed5b151107db53ba8e77d023491651444920eb09bb9f3a36486f7c696c` |
