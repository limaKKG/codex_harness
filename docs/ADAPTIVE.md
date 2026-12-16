# Adaptive Codex routing

Use one plan to specify the work and its risk. The harness selects the model and reasoning effort locally, without another model call for classification. Selection uses explicit rules. It does not learn prices or adjust to a live account quota.

```bash
./team -C /path/to/project install --host codex --model-profile adaptive --upgrade
./team -C /path/to/project doctor --native
./team -C /path/to/project doctor
```

Open a fresh Codex session in that project and ask `$product-team` to handle the objective. For example, “Normalize the logs, diagnose the failed imports, then fix and independently review the parser.” Ask for the plan first if you want to inspect it. The parent stays on its current model. Claude Code keeps its own settings. For a fixed policy repeat the install command with `split`. Existing runs retain their settings snapshot.

## Decision table

| Assignment | Normal | Escalation |
|---|---|---|
| Mechanical extraction or log normalization | Sol 6.2 low | Medium for complex work or first retry, Astra xhigh for critical work or second retry |
| Implementation | Sol 6.2 medium | High for complex work or first retry, Astra xhigh for critical work or second retry |
| Screenshot comparison or browser inspection | Terra 6.1 medium | Astra xhigh for elevated risk or retry |
| Independent review | Astra 6.3 high | Xhigh for elevated risk or retry |
| Research and evidence synthesis | Astra 6.3 xhigh | Max for complex or critical research or retry |
| Diagnosis | Astra 6.3 xhigh | Max for critical incidents or second retry |
| Final audit | Astra 6.3 xhigh | Fresh independent auditor on the checked revision |

All Astra routes use 6.3. Elevated risk means `complex` or `critical`. A critical task starts at the stronger setting. Escalations are bounded by the existing retry and revision allowances. `specialist` starts with role defaults, with code-tier specialists following the implementation policy. Controller consultations and repair triage use xhigh. Standard delivery uses high, rising to xhigh for critical work. `--quality max` controls independent QA and budgets separately.

## Plan and inspect

In native Codex the coordinator adds `purpose` and `complexity` when `work start` exposes `audit_route`. Only adaptive Codex plans accept those fields. Example plan for the parser change after diagnosis follows.

```json
{"tasks":[{"id":"parser","role":"team_builder","mode":"write","title":"Fix import parsing","paths":["src/parser.py"],"depends_on":[],"acceptance":["Replay the failed import and confirm valid rows are unchanged"],"purpose":"implementation","complexity":"normal"}]}
```

Use `routine`, `implementation`, `visual`, `review`, `research`, `diagnosis` or `specialist`. Missing purpose uses title cues in English or Russian and the role. Complexity defaults to `normal`. Specify purpose explicitly when titles are ambiguous. A research tool can require implementation. A designer writing code needs an implementation route. Mark multi-component work with hard-to-verify assumptions `complex` and high-impact changes with difficult recovery `critical`.

```bash
.codex-team/bin/team work plan RUN --file plan.json --compact
.codex-team/bin/team work show RUN --compact
.codex-team/bin/team work show RUN
```

Read `board.parser.model_plan.work`, `board.parser.model_plan.review` and `audit_route` before spawning. In this example the first two targets are Sol medium and Astra high. A rejection raises the next targets to Sol high and Astra xhigh. An explicit retry immediately after rejection counts the same failure once. Repeated final repairs track the original task.

The native host performs delegation. A named child with explicit settings and a scoped packet can follow the per-task plan. A role-only host may be limited to the installed role defaults. A running child may keep its original model throughout a revision. The dashboard distinguishes planned, claimed and reported assignments. Only record model or effort values actually exposed by the host. A missing report means unknown. Use full status for handoff, evidence, customized roles, drift, project guidance and acceptance. Compact status keeps steering and questions. Worker packets, review tokens, proof and audit requirements are unchanged.

The unattended controller asks the stream lead for purpose and complexity, selects each request and sends the model and effort to the Codex app server. Its traces distinguish requests and observed reroutes. Check the CLI catalog with `doctor` and the native definitions with `doctor --native`. Native availability also depends on the active host. Check that separately. Resolve unsupported routes or customized roles explicitly before relying on them.

The defaults are in [defaults.toml](../codex_team/resources/defaults.toml). Project `[models.TIER]` settings override candidate lists and effort. The profile pins the first candidate. Native `[native.codex.TIER]` overrides take precedence for that host. Preserve manual role edits and inspect installation warnings. The eight tiers are `fast`, `standard`, `code`, `hard_code`, `visual`, `review`, `deep` and `frontier`.

## Measurements and limits

A local blind review compared the previous split review setting with the adaptive default. Four fresh Astra 6.3 workers reviewed the same frozen three-case Python packet without tools. The order was high, xhigh, xhigh, high. An independent grader scored anonymized answers against a prewritten rubric. Each worker found both defects and accepted the unchanged control without false positives.

| Effort | Scores | Total tokens per turn | Output tokens per turn | Elapsed seconds |
|---|---|---|---|---|
| high | 12/12, 12/12 | 20,960 and 20,949 | 381 and 372 | 10.941 and 9.597 |
| xhigh | 12/12, 12/12 | 20,889 and 20,944 | 312 and 367 | 8.403 and 9.550 |

Host totals include 19,871 cached input tokens per turn. High averaged **38 more tokens**. This small, ceiling-scoring exercise cannot establish general quality parity, latency or savings. No price estimate is implied. Sol implementation and Terra visual accuracy need separate project evidence.

A separate measurement compared the full and compact JSON for the same disposable native plans. Estimates use `js-tiktoken@1.0.21` with `o200k_base`. An eight-task plan went from 5,047 to 974 tokens. A nine-task status read with a replacement worker, a second claim and an open question went from 6,228 to 1,221. This is roughly 80% less text for those reads alone. Paths, task titles, skill selections and input history affect the result. The host can tokenize and cache differently.

Routing checks covered native plans, claims, retries, repairs and a simulated app server including recovery. These checks verify selection and handoff behavior. To evaluate the tradeoff on a real project, compare frozen tasks under both profiles with identical checks, independent grading and the same retry limits. Record first-pass acceptance, escaped defects, repairs, actual input, cache, output and elapsed time per accepted task. Keep the stronger route for a category if correctness regresses or retries erase the savings.
