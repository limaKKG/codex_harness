# Automatic and adaptive model selection

Use one plan to specify the work and its risk. The harness selects the model and reasoning effort locally, without another model call for classification. Selection uses explicit rules. It does not learn prices or adjust to a live account quota.

## Discover available models

Use `team` below for the launcher in the target project. The following commands inspect model lists without submitting a prompt.

```bash
team doctor
team doctor --native --provider codex
team doctor --provider antigravity
```

The first command previews controller choices, the second includes native Codex overrides and the third reads `agy models`. Run `team doctor --native` separately to inspect installed role files and configured tiers. A listed model can still be subject to account restrictions or a different catalog in the active app.

| Choice | How models are selected |
| --- | --- |
| `auto` (default) | Read a provider catalog and resolve the eight assignment tiers at run start. Available for native Codex, native Antigravity and unattended Codex. |
| `host` | Use the native host's model controls without a catalog lookup. This is the Claude Code policy. |
| `adaptive` | Use the task rules below with specific Codex versions pinned. |
| `split` | Use the [fixed Codex role mapping](SPECIALISTS.md#split-models-by-assignment). |

Run `team work start "your objective"` for a native ledger or `team run "your objective"` for unattended Codex execution. Both use automatic routing and [automatic parallelism](ORCHESTRATION.md#automatic-parallelism) by default. Inspect `model_profile`, `auto_parallel` and `parallel` in the doctor output. Each run keeps its saved policy on resume.

A project can pin a profile in `.codex-team/team.toml`. Override the project for one run with `--model-profile auto` or persist the change with `team install --upgrade --host codex --model-profile auto`. An unprofiled project keeps its native Codex role overrides on upgrade. The `deep` override carries over to `review`, and `standard` carries over to `visual` and the researcher role. An explicit `review` or `visual` setting wins. Supplying a catalog alone leaves these choices intact. An explicit model profile applies overrides only to their named tiers. If there is no Codex CLI and no explicit model configuration, native Codex reports a warning and records `host`. Requested catalogs, model pins and explicit executables still require valid inputs.

Codex discovery uses [app-server model/list](https://developers.openai.com/codex/app-server/#list-models-modellist). Selection prefers Luna for routine work, Sol for general work and difficult implementation, Terra for visual work and Astra for reviews and deeper reasoning. Within the preferred family, support for the requested effort takes priority, followed by numeric version order. For ordinary implementation, Sol and Terra compete on effort support and version. Terra wins an exact tie to preserve the earlier coding preference. For example, 6.10 sorts after 6.9. Hidden models and models explicitly lacking image input for the visual tier are excluded. When the preferred family is unavailable the resolver tries alternatives from the catalog. An unsupported preferred effort falls back to the model's declared default when available.

An explicit Codex `[models.TIER].candidates` list is tried in order. Use `"@auto"` for family selection or `"@default"` for the provider default. A list of concrete IDs alone fails if none match. A native `[native.codex.TIER]` override of `model` or `effort` takes precedence and must be available. Check custom role definitions in full status. An installed custom model can differ from the target in a managed role.

When the active host supplies a different catalog, pass `--catalog FILE` to native `work start` or `doctor`. Use a JSON object with `provider` and `models` as printed by the corresponding automatic doctor command. Keep those entries specific to the selected host, including supported efforts and input modalities. Explicit snapshots remain local inputs. Native runs save the inventory source, count, digest and chosen routes. The Codex controller checks saved IDs, visibility, visual compatibility and efforts against the runtime on resume. It stops on incompatibility. Start a fresh run to adopt newly available models.

## Antigravity sessions

Install the native roles with `--host antigravity` or `--host all`. Antigravity defaults to automatic routing. In an existing Antigravity chat, start a ledger and continue there. To choose models in Antigravity itself, pass `--model-profile host` and use the app's model selector.

```bash
team work start --provider antigravity "Investigate the import failure, repair it and verify recovery"
team work launch RUN --preview
```

Replace `RUN` with the returned ID. When starting from a terminal, `team work launch RUN` opens an interactive Antigravity coordinator on the saved ledger and sends the coordination prompt. This can consume account quota. The CLI checks a requested ID against the current list again before launch. The coordinator defaults to the deep route. Supply `--session-model ID` at start to request another listed coordinator, including an Orchestrator variant. Use `CODEX_TEAM_AGY` if `agy` is outside PATH.

Antigravity effort variants are part of the ID. The resolver prefers a listed Harmony model for review, deep and frontier sessions. Other choices follow effort, version and catalog order on ties. The Harmony preference is a project rule. It makes no claim about model benchmarks. Orchestrator entries are reserved for the coordinator. For an exact session preference set `model` under `[native.antigravity.TIER]` to the full ID from the listing. An unavailable pin stops automatic routing. No model is silently borrowed from a different provider.

[Native Antigravity subagents](https://antigravity.google/docs/subagents/) use their configured `inherit`, `flash` or `pro` selector. `model_plan` distinguishes those selectors from exact session IDs. The [CLI model flag](https://antigravity.google/docs/cli/reference/) applies to a whole session. When explicitly running an assignment from a terminal, use `team work launch RUN --task TASK --agent OWNER --preview` after a claim or independent `review-start`. Omit `--preview` to open the corresponding session in its assignment directory. The launcher requests plan mode for reads and reviews. One launcher session can use each assignment at a time. Close the assignment session before submitting, reviewing or retrying. Other tasks can run concurrently. The coordinator still submits the work, records evidence and integrates the reviewed revision. A requested ID alone never counts as a host report.

## Pinned adaptive Codex profile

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

This table describes the pinned adaptive profile. Automatic routing uses the same escalation rules with models resolved from the catalog. Elevated risk means `complex` or `critical`. A critical task starts at the stronger setting. Escalations are bounded by the existing retry and revision allowances. `specialist` starts with role defaults, with code-tier specialists following the implementation policy. Controller consultations and repair triage use xhigh. Standard delivery uses high, rising to xhigh for critical work. `--quality max` controls independent QA and budgets separately.

## Plan and inspect

Native plans accept `purpose` and `complexity` when `work start` exposes `audit_route` or automatic parallelism is enabled. Example plan for the parser change after diagnosis follows.

```json
{"tasks":[{"id":"parser","role":"team_builder","mode":"write","title":"Fix import parsing","paths":["src/parser.py"],"depends_on":[],"acceptance":["Replay the failed import and confirm valid rows are unchanged"],"purpose":"implementation","complexity":"normal"}]}
```

Use `routine`, `implementation`, `visual`, `review`, `research`, `diagnosis` or `specialist`. Missing purpose uses title cues in English or Russian and the role. Complexity defaults to `normal`. For older controller responses, automatic routing validates the complete legacy or split plan before inferring any missing purpose from role and brief and using normal complexity. Mixed or malformed plans fail validation. Specify purpose explicitly when titles are ambiguous. A research tool can require implementation. A designer writing code needs an implementation route. Mark multi-component work with hard-to-verify assumptions `complex` and high-impact changes with difficult recovery `critical`.

```bash
.codex-team/bin/team work plan RUN --file plan.json --compact
.codex-team/bin/team work show RUN --compact
.codex-team/bin/team work show RUN
```

Read `board.parser.model_plan.work`, `board.parser.model_plan.review` and `audit_route` before spawning. With the pinned adaptive profile the first two targets are Sol medium and Astra high. A rejection raises the next targets to Sol high and Astra xhigh. An explicit retry immediately after rejection counts the same failure once. Repeated final repairs track the original task.

The native host performs delegation. A named child with explicit settings and a scoped packet can follow the per-task plan. A role-only host may be limited to the installed role defaults. A running child may keep its original model throughout a revision. The dashboard distinguishes planned, claimed and reported assignments. Only record model or effort values actually exposed by the host. A missing report means unknown. Use full status for handoff, evidence, customized roles, drift, project guidance and acceptance. Compact status keeps steering and questions. Worker packets, review tokens, proof and audit requirements are unchanged.

The unattended controller asks the stream lead for purpose and complexity, selects each request and sends the model and effort to the Codex app server. Its traces distinguish requests and observed reroutes. Check the CLI catalog with `doctor` and the native definitions with `doctor --native`. Native availability also depends on the active host. Check that separately. Resolve unsupported routes or customized roles explicitly before relying on them.

The defaults are in [defaults.toml](../codex_team/resources/defaults.toml). Project `[models.TIER]` settings override candidate lists and effort. The split and adaptive profiles pin the first candidate. Native `[native.codex.TIER]` overrides take precedence for that host. Preserve manual role edits and inspect installation warnings. The eight tiers are `fast`, `standard`, `code`, `hard_code`, `visual`, `review`, `deep` and `frontier`.

## Measurements and limits

A local blind review compared the previous split review setting with the adaptive default. Four fresh Astra 6.3 workers reviewed the same frozen three-case Python packet without tools. The order was high, xhigh, xhigh, high. An independent grader scored anonymized answers against a prewritten rubric. Each worker found both defects and accepted the unchanged control without false positives.

| Effort | Scores | Total tokens per turn | Output tokens per turn | Elapsed seconds |
|---|---|---|---|---|
| high | 12/12, 12/12 | 20,960 and 20,949 | 381 and 372 | 10.941 and 9.597 |
| xhigh | 12/12, 12/12 | 20,889 and 20,944 | 312 and 367 | 8.403 and 9.550 |

Host totals include 19,871 cached input tokens per turn. High averaged **38 more tokens**. This small, ceiling-scoring exercise cannot establish general quality parity, latency or savings. No price estimate is implied. Sol implementation and Terra visual accuracy need separate project evidence.

A separate measurement compared the full and compact JSON for the same disposable native plans. Estimates use `js-tiktoken@1.0.21` with `o200k_base`. An eight-task plan went from 5,047 to 974 tokens. A nine-task status read with a replacement worker, a second claim and an open question went from 6,228 to 1,221. This is roughly 80% less text for those reads alone. Paths, task titles, skill selections and input history affect the result. The host can tokenize and cache differently.

Routing checks covered native plans, claims, retries, repairs and a simulated app server including recovery. These checks verify selection and handoff behavior. To evaluate the tradeoff on a real project, compare frozen tasks under both profiles with identical checks, independent grading and the same retry limits. Record first-pass acceptance, escaped defects, repairs, actual input, cache, output and elapsed time per accepted task. Keep the stronger route for a category if correctness regresses or retries erase the savings.
