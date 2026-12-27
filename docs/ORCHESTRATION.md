# Where parallel agents pay off

For ongoing work across product areas, see [SOTA mode](SOTA.md) for manager backlogs, cross-team decisions and separate capacity limits.

**For ordinary native runs, start with the default capacity of four.** Under [automatic parallelism](#automatic-parallelism) that fits four lightweight readers or two ordinary writers. Try six on wide workloads when the host can also accommodate independent review. First get a submission reviewed and integrated as soon as it unblocks other work. An available author cannot start a task whose contract is still awaiting review.

This study uses Codex Team 0.9.0 at `b2a75b9` as its baseline. It covers the native ledger and the separate unattended controller. The local measurements below come from three different experiments. The historical timings can include both human and model work. None measures a change in real inference cost or proves an end-to-end speedup.

## Where time went in seven completed runs

I replayed the event streams for all seven completed native runs available in this repository before 21 December 2026. They contained 48 tasks with a four-author limit. Six runs reached four concurrent assignments, but only two had another eligible task waiting at that point.

| State during the run | Seconds across 10,109 seconds | Share |
| --- | ---: | ---: |
| All four author slots occupied | 2,119 | 21.0% |
| All four occupied **and** another task eligible | 822 | 8.1% |
| At least one author slot open and a task eligible | 488 | 4.8% |
| At least one submission awaiting a verdict | 4,150 | 41.1% |
| At least one approved task awaiting integration | 8 | 0.08% |

These rows overlap. The denominator sums wall time from the first to the last ledger event of each run, including planning, checks and pauses. For each interval, reconstruct the plan in insertion order using the task count at each extension. Apply claims, submissions, verdicts, retries and integrations in event order. Count `claimed` and `revise` as occupied. A queued task becomes eligible when all its dependencies are integrated. Replaying this way reproduced every observed claim's eligibility. Raw event data stays local.

A pending verdict includes useful reviewer work, host waits and coordinator delays. These historical runs predate review-start markers. Host utilization was unavailable. The largest run accounted for 726 of the 822 seconds with a queue at capacity. These observations motivate a test of earlier independent review on large graphs. They cannot establish recoverable time or a universal bottleneck.

There is also a reason to keep small changes small. In the [earlier incident-triage comparison](VERIFICATION.md), one agent and the forced four-builder workflow both passed 58/58 held-out checks. Generation took 153.72 s and 458.39 s respectively. The team run included environment recovery, four reviews and an audit. One generation per condition cannot separate those costs.

## Core responsibilities and extension points

| Responsibility | Keep in the portable Python core | Put behind a replaceable boundary |
| --- | --- | --- |
| Decide what can run | Validate the dependency graph, path ownership, limits, retries and who can approve each revision. Preserve a deterministic fallback. | Rank eligible tasks by downstream work, deadlines or measured durations. Show the reason and allow the coordinator to override ranking. |
| Execute and recover | One authoritative ledger, isolated worktrees, serialized Git integration and recovery receipts. The active host owns native child creation and live status. | Host adapters, model tiers, optional external job runners and project resource limits. A scheduler cannot increase a host quota. |
| Pass useful context | Pin instructions, identify the task, dependency results, evidence, approved revision and remaining uncertainty. Preserve manual choices. | Domain skills, role prompts, reference files and specialized tools loaded only for the current stage. |
| Accept results | Bind submissions, verdicts, required checks and final evidence to the exact candidate and delivery state. Preserve the independent native audit. | Project journeys, behavioral probes, blinded grading and optional extra reviewers with distinct hypotheses. |
| Learn from runs | Keep small, local event records with observable status and failure types. Preserve unknown usage as unknown. | Offline evaluation and tuning on held-out tasks. Keep external telemetry opt-in. |

### How to staff a change

1. **Define the observable result.** Write down a success case, a relevant failure case and how the combined result will be inspected. For a narrow change, start with one owner. Let a reviewer challenge the sealed candidate independently.
2. **Resolve shared contracts.** Give the producer ownership of the API, schema or fixture. Split research by question and engineering by independently deliverable paths. Name the exact producer in `depends_on`. In the unattended planner, stream-wide `after` waits for every upstream task ([join_plan](../codex_team/contracts.py)).
3. **Run eligible assignments.** Refresh `team work show RUN --compact --host-slots N` with the number of immediately available worker slots after allowing for review. Integrate approved work, arrange independent reviews for submitted work, then fill vacancies. Reconsider after each event. Avoid waiting for the slowest unrelated task.
4. **Review and verify.** Have the reviewer identify the exact submission and reproduce failures. Check the integrated revision and retain the runtime artifacts. Use a fresh auditor for native completion. For unattended runs, `--quality max` adds calibrated behavior, adversarial and integration lanes plus an audit. The standard controller has a lighter delivery evaluation.
5. **Repair from evidence.** Return the failure to its owner. Refresh affected read results and re-run acceptance on the new revision. Publish a repaired task's current evidence before a dependent uses it. Treat unavailable infrastructure as a verification gap.

For example, when adding an export API, the schema owner can work alongside a researcher checking sample files and a verifier designing an independent malformed-input case. Backend and client owners can start on separate paths after the schema integrates. A public CLI round-trip requires both. A reviewer can already be checking the first submitted implementation while the other is running. A global planning or review barrier would delay this path.

### Changes in this delivery

- **Native dispatch.** [The board](../codex_team/native.py) retains `ready` in plan order. [The scheduler](../codex_team/scheduler.py) suggests as many tasks as fit the author limit and optional free host slots. It ranks by the longest queued downstream chain in dependency edges, discounts paths blocked by conflicts and breaks ties by plan order. `dispatch.review` and `dispatch.integrate` expose work that can release dependencies. The host still dispatches. A recommendation reserves nothing. Claims validate current state under the ledger lock.
- **Unattended repair.** At baseline, a repair of A followed by B could deliver the old A packet to B. In A → read → B, both writers could start together. [The repair path](../codex_team/runner.py) now preserves precedence through tasks left untouched, retains direct dependency inputs, publishes the integrated result with its repair receipt and rechecks affected reads at the final revision. An intermediate read can use an extra turn. If interrupted after a cherry-pick, recovery checks the durable integration intent against Git before re-evaluating dependencies. Reproductions use disposable Git and SQLite with simulated agent replies.
- **Skills.** A title such as `Fix React checkout` used to suppress `Use $project-verification` in acceptance. The companion routing change honors positive named methods in criteria alongside title matches. Automatic keyword matching in criteria still serves as a fallback. Explicit native `skills` arrays, including `[]`, take precedence. See [selection rules](CAPABILITIES.md).

## How much work can scheduling save?

The [unattended scheduler](../codex_team/scheduler.py) already waits for the first completion and refills free slots. Its callback succeeds after integration. The native coordinator chooses when to act. The [native dispatch experiment](experiments/dispatch.py) runs the new recommendation function against exactly the same synthetic inputs as an input-order baseline.

Each row sums the completion times of 768 graphs of 18 tasks with independently sampled costs from 1 to 8 ticks. Lower is better. Both policies refill continuously. The last column counts outcomes when switching from plan order to longer chains first.

| Author slots | Plan order, ticks | Longer chains first, ticks | Faster / tied / slower graphs |
| ---: | ---: | ---: | ---: |
| 2 | 33,443 | 32,932 | 311 / 319 / 138 |
| 4 | 22,754 | 22,370 | 209 / 487 / 72 |
| 6 | 20,914 | 20,661 | 124 / 618 / 26 |
| 8 | 20,381 | 20,259 | 56 / 706 / 6 |

- **Ranking** reduced the four-slot sum by 1.69%. The worst regression was 22 → 26 ticks (seed `38411444`). A long independent task can be more urgent than several short linked steps. With equal costs the four-slot reduction was 1.50%. The ranking has no duration estimates.
- **Capacity** reduced the ranked sum by 7.64% going from four to six, then by 1.95% going to eight. Six was an additional sensitivity check after comparing two, four and eight.
- **Refill timing** had a larger effect in this model. Four slots and input order took 29,373 ticks with a hypothetical wait for each whole batch, versus 22,754 with rolling refill (22.53% less). This illustrates a coordination mistake to avoid. The existing unattended scheduler already refills continuously.

Graphs use topological input order with 256 fixed seeds at each forward-edge probability of 5%, 15% and 30%. Each row uses the same graphs. Review and integration are instantaneous. Delays from model launches, tools, quotas, reviewer availability, merge conflicts and retries are absent. The broader simulation independently checked 2,304 schedules against a tick-by-tick implementation. The smaller published replay below exercises the actual ranking code.

```bash
PYTHONPATH=. python3 -B docs/experiments/dispatch.py
```

## What LangGraph would change

[LangGraph's graph runtime](https://docs.langchain.com/oss/python/langgraph/pregel) operates in steps. Parallel nodes publish updates at a step boundary. [Send](https://docs.langchain.com/oss/python/langgraph/use-graph-api) is useful for data-dependent fan-out. The [Functional API](https://docs.langchain.com/oss/python/langgraph/functional-api) supports task futures and replay. On resume, an unfinished side effect can run again. Git integration, release and agent submission still need stable operation identities and recovery checks.

I ran a [local timing probe](experiments/graph_probe.py) with Python 3.14.2 and [LangGraph 1.3.5](https://pypi.org/project/langgraph/1.3.5/). A fast task sleeps 20 ms, its child sleeps 60 ms and an unrelated task sleeps 100 ms. Each implementation receives one warm-up and ten trials in rotating order. The primary observation is whether the child starts before the unrelated task finishes.

| Implementation | Configured concurrency | Overlap | Median elapsed |
| --- | ---: | ---: | ---: |
| Existing `run_graph` | 2 | 10/10 | 101.1 ms |
| `StateGraph` with separate nodes | 2 | 0/10 | 164.6 ms |
| `StateGraph` with the fast task and child grouped in one node | 2 | 10/10 | 102.5 ms |
| Functional API with two submitted tasks and one dependent | 2 | 0/10 | 185.3 ms |
| Same Functional API | 3 | 10/10 | 103.1 ms |

The grouped graph overlaps by keeping a chain within one node. That changes where a graph can checkpoint the chain. The functional trace at limit two started the slow task after the fast one finished. Raising that limit changed the overlap in this configuration. No model calls, checkpointers, real tools, network latency or Git work ran inside this probe. Timings are local and illustrative. An application can implement rolling dispatch inside a node, which leaves it responsible for that scheduling logic.

To repeat, use a temporary virtual environment. The optional probe never runs in normal installation or the controller. Transitive versions may vary.

```bash
probe=$(mktemp -d)
python3.14 -m venv "$probe/env"
"$probe/env/bin/python" -m pip install --only-binary=:all: langgraph==1.3.5
LANGSMITH_TRACING=false LANGCHAIN_TRACING_V2=false PYTHONPATH=. \
  "$probe/env/bin/python" -B docs/experiments/graph_probe.py
```

### When an external engine earns its place

| Option | Useful when | Condition for adoption |
| --- | --- | --- |
| Current native host + standard library | Interactive coding, scoped analysis, Git changes, local recovery | Default. The host owns execution. [Codex](https://learn.chatgpt.com/docs/agent-configuration/subagents) caps concurrently open spawned threads separately. [Claude Code agent teams](https://code.claude.com/docs/en/agent-teams) are optional and experimental. |
| LangGraph behind one optional task | A bounded research process dynamically branches over many sources, pauses for input and resumes a synthesis | Compare a read-only prototype with a plain Python loop on retries and interruptions. Return one artifact and source packet under the existing task ID. Keep approval, Git, provider settings and release in the harness. |
| Code-controlled API workers | A project explicitly needs an API-backed service outside the native host | [Agents SDK patterns](https://openai.github.io/openai-agents-python/multi_agent/) support structured routing and evaluator loops. Establish separate execution and usage authorization before introducing another model client. |
| Durable service such as Temporal | A real queue must outlive a machine and run across hosts | Require a cross-machine recovery test, versioned [workflow replay](https://docs.temporal.io/workflow-definition), [idempotent activities](https://docs.temporal.io/activity-definition) and a single authority for side effects. The local ledger already handles same-machine resume. |

## Automatic parallelism

New native and unattended runs use automatic scheduling. The default ceiling is four in standard quality and eight in maximum quality. Both modes also default to [automatic model selection](ADAPTIVE.md) where supported. `team work start "your objective"` creates a native ledger and `team run "your objective"` starts the separate controller.

To set a different automatic ceiling for all new runs, change the existing `[run]` table. You can omit `parallel` if it is already unset. A numeric `parallel` selects fixed scheduling and cannot be combined with `max_parallel`. For one invocation use `--max-parallel N` to change the automatic ceiling or `--parallel auto` to use the current numeric limit as a weight budget. Resuming a controller run preserves its saved policy unless you explicitly change it.

```toml
[run]
parallel = "auto"
max_parallel = 12
```

A normal read uses one unit. A write uses two. Add one unit for research, diagnosis or elevated complexity, counted once even when several apply. A single assignment can always fit an otherwise empty ceiling. With a ceiling of twelve the scheduler can admit twelve simple reads, six ordinary writers or four complex writers. These weights are explicit scheduling heuristics. They estimate neither token spend nor inference speed.

The native coordinator reads `dispatch.recommend` after every transition. `dispatch.capacity` shows active and held work, the weight already reserved, the projected total and how many assignments fit. `open_slots` alone omits task weight. Pending submissions and approvals retain their reservation through integration so a reviewer can request changes within the same ceiling. Review or integrate these first to unblock the queue. Resource names still exclude competing work and `--host-slots` still limits each recommendation. `work metrics` reports peak task weight separately from peak occupied author slots.

The Codex controller applies the same weights to running graph tasks, repairs and turns, and treats concurrent planning calls as complex work. It refills as each completion unlocks more work. For a fixed limit use `--parallel N`. Both modes keep total tasks, turns, tokens and provider limits separate.

## Running up to 100 workers

Use **native mode** for visible children of the current Codex, Claude Code or Antigravity chat. Use the **unattended controller** when you want a separate Codex process to launch and refill worker threads. A concurrency limit is a ceiling. Dependencies, available host slots, service quotas and budgets all affect the number that can actually run. Start small when capacity is unknown.

### Native chat

For example, ask the coordinator to “Review these 100 modules independently. Use up to 100 parallel workers within host capacity, keep one review slot free when needed, then combine the findings.” If this scale is routine, set `max_parallel = 100` and `max_tasks = 110` in the project’s `[run]` table and leave `parallel` unset. For one run the coordinator can supply those limits directly.

```bash
./.codex-team/bin/team work start --max-parallel 100 --max-tasks 110 \
  'Review 100 modules independently and combine the findings'
```

This starts a ledger. The coordinator submits a native plan and invokes the host's delegation tools. Give each module an owner. A final task can depend directly on all 100 module IDs and receives their reviewed handoffs in the declared order. Nine slots in the task budget remain for repairs and discoveries. The native limits stay fixed for this run.

If the host has six free slots, use `team work show RUN --compact --host-slots 6 --reserve-review 1`. With a submission awaiting review the board recommends up to five new authors. Otherwise it can recommend six. Send independent assignments before waiting on any one worker. Refresh after each change and refill as soon as a slot and a task are available. An author sent back for revision can occupy a slot already refilled, so check actual host capacity again. A host with fewer slots can still work through the entire graph.

### Direct controller batch

For a known list, use `team run --batch batch.json --plan 'Review each listed module'`. Supply the overall brief as text or with `--file`. The batch file is a separate UTF-8 JSON document of up to 1 MiB. It replaces the director's initial routing and lead planning turns. The controller pins the validated assignments and keeps the normal skill selection, dependency ordering, writer isolation, independent writer reviews, configured checks and final director decision. The controller can also plan from an ordinary brief when you omit `--batch`.

Here is a two-task example for a backend project. Save it as `batch.json` and use paths from the project’s committed snapshot. For a larger list, repeat the task records with unique IDs. Each record can include an optional `purpose` or `complexity` from the [assignment rules](ADAPTIVE.md#plan-and-inspect). Automatic modes infer missing purpose using the brief and role.

```json
{
  "stream": "backend",
  "acceptance": ["Report a specific finding or a supported all-clear for each module."],
  "requires_regression": false,
  "tasks": [
    {"id": "orders", "role": "backend_engineer", "mode": "read",
     "brief": "Check how orders handle missing IDs.", "paths": ["src/orders.py"],
     "depends_on": [], "acceptance": ["Cite the input check and its failure behavior."]},
    {"id": "invoices", "role": "backend_engineer", "mode": "read",
     "brief": "Inspect duplicate invoice handling.", "paths": ["src/invoices.py"],
     "depends_on": [], "acceptance": ["Trace a repeated request through the write path."]}
  ]
}
```

```bash
./.codex-team/bin/team run --batch batch.json --plan --max-parallel 100 \
  --max-tasks 100 --max-turns 120 --non-interactive 'Review each listed module'
```

This command starts Codex turns and can incur usage. The two-task example starts at most two workers. With 100 independent read tasks the controller can start 100 workers, then issue one delivery turn. `--plan` runs the read tasks, skips configured project checks and rejects writers. Omit it for writes. Use one eligible stream and its specialist names from `team roster`. Every writer needs owned paths. Order overlapping writers with `depends_on`. For behavior changes under `--quality max`, set `requires_regression` to true. A batch cannot request `--council always` or `--review-design`.

| Control | What it covers |
| --- | --- |
| `--max-parallel` | Automatic capacity from 1 to 100 shared by workers, reviews and QA. Standard mode defaults to four. |
| `--parallel` | Use `auto` for weighted scheduling or an integer from 1 to 100 for a fixed turn limit. |
| `--max-tasks` | All planned tasks, including dependent tasks. Standard mode defaults to 18. |
| `--max-turns` | Standard mode defaults to 45. A direct batch needs at least one turn per task, one extra per writer for review, and one for final delivery. Allow 201 or more for 100 writers. Budget separately for QA, retries and decisions. |
| `--max-tokens` | Gates new turns on reported usage. Many simultaneous turns can overshoot the limit before usage arrives. |

Raising concurrency leaves the other budgets unchanged. The controller rejects a batch before the first turn if there are too many tasks or too few turns for the plan. Use `team resume RUN --max-parallel 8 --max-turns 250` to adjust an interrupted controller run. Resume uses the saved graph even if the original JSON file changes or disappears. Check `team status RUN` and `team trace RUN --format chrome` to inspect progress and overlapping requests. Allow disk space for separate writer and review checkouts. See the [offline verification](VERIFICATION.md#parallel-launches) before sizing a live job.

## Operating the coordinator

### Decide what to start next

`team` here means `./.codex-team/bin/team` in the original project. Use `team work show RUN --compact --host-slots 3 --reserve-review 1` when three additional host workers can run. If a submission lacks a recorded reviewer, the board withholds one of those slots from its author recommendations. Once a reviewer starts, recompute free host slots. When there is no waiting submission the reservation falls to zero. Set `--host-slots 0` when full. Omit both flags if host availability is unknown.

The board returns all dependency-ready IDs in `ready`. The suggested order in `dispatch.recommend` also respects active resources and avoids recommending two tasks for the same resource. `resource_conflicts` maps each affected task to resources and their current or proposed owners. `review` lists unassigned reviews. `reviewing` lists submissions with explicit start markers when present. `integrate` lists approved tasks. Check the host for actual activity before resuming or reassigning an agent.

### One contract, two consumers

Plan a small API change as three tasks. The server and client can start together after the contract integrates. If both need the same exclusive fixture, declare the same resource on both tasks, or isolate their fixtures and use different names.

```json
{"tasks":[
  {"id":"shape","role":"team_builder","title":"Publish the order schema","mode":"write","paths":["api/schema.json"],"depends_on":[],"acceptance":["Valid order parses","Missing id is rejected"],"evidence_mode":"criteria"},
  {"id":"server","role":"team_builder","title":"Implement the API endpoint","mode":"write","paths":["server"],"depends_on":["shape"],"resources":["db-fixture"],"acceptance":["Reject a missing id through the HTTP endpoint"]},
  {"id":"client","role":"team_builder","title":"Render the order in React","mode":"write","paths":["client"],"depends_on":["shape"],"resources":["phone-lab"],"acceptance":["Render the returned order and show validation errors"]}
]}
```

Save the plan as `plan.json` outside the writer worktrees. Start the run, then use its ID, actual host identities and the token returned by submission. The observations below illustrate a reviewer who has exercised both fixtures.

```bash
team work plan RUN --file plan.json --compact
team work claim RUN shape --agent AUTHOR
# The author edits api/schema.json in the returned cwd.
team work submit RUN shape --agent AUTHOR --summary 'Order contract and validation' --artifact api/schema.json
team work review-start RUN shape --agent REVIEWER --submission TOKEN
team work review RUN shape --agent REVIEWER --submission TOKEN --verdict pass \
  --evidence 'Checked the two order fixtures in the sealed checkout' \
  --criterion 1 'Valid order parsed with id 12' --criterion 2 'Missing id raised the expected validation error'
team work integrate RUN shape
team work show RUN --compact --host-slots 2 --reserve-review 1
team work claim RUN server --agent SERVER_AUTHOR
team work claim RUN client --agent CLIENT_AUTHOR
```

Each claim returns `dependency_handoffs` for direct integrated producers. The [artifact helper](../codex_team/handoffs.py) hashes up to eight named regular files from the sealed Git tree, each at most 1 MiB. It includes a short conclusion, candidate commit, integrated revision and metadata. No file bodies travel through this field. Paths are literal, repository-relative and at most 512 UTF-8 bytes. Changing the artifact list requires a fresh verdict. A consumer sees `current`, `changed` or `missing` against its own base. Stop relying on stale inputs and inspect the newer revision before continuing. A resumed claim keeps its original base.

Resource names are lowercase slugs, such as `port-8080`. A claim takes all its resources under the run lock and retains them through review, correction and conflict until integration or retry. Names coordinate this run only. The ledger cannot keep a process in a different run from occupying the same port. Use `depends_on` for ordering and a real producer/consumer check for compatibility. [AsynCodeBench](https://arxiv.org/abs/2609.32662) evaluates dependencies explicitly. [NP-Bench](https://arxiv.org/abs/2610.07261) illustrates why the merged result matters. The latter includes simulations and a small live study.

### Read the timing report

Run `team work metrics RUN` on an active or completed ledger. [Event replay](../codex_team/metrics.py) spans the first through last recorded events. Wall intervals can include human pauses and model work. Times in different rows overlap.

| Signal | How to use it |
| --- | --- |
| `seconds.dependency_ready_at_capacity` | Compare with `availability.eligible_at_capacity_seconds`. The latter excludes tasks waiting for resources. Try more authors only if useful independent work frequently waits. |
| `availability.resource_blocked_seconds` | At least one otherwise ready task was blocked by a held resource. Prefer independent fixtures when safe. |
| `availability.eligible_with_open_slots_seconds` | Look for a delayed dispatch or a tighter host limit. The ledger cannot observe free host threads. |
| `tasks.<id>.submissions` | Separate time to first review assignment from elapsed time after it, including reassignment. Without a start marker, only the combined pending-verdict interval is known. |
| `longest_integrated_chain` | The completed dependency path with the largest sum of first-claim to integration durations, including waiting, retries and review. Gaps between tasks are excluded. This is a retrospective measure. |
| `gaps`, `usage`, `checks` | Inspect incomplete histories before comparing runs. Unknown usage stays null. Check durations require paired events. |

A second start by the same reviewer on the same token is idempotent. A different independent reviewer can take over. Each marker counts for final-auditor independence. Old verdicts without start events remain valid. The local timing report omits prompts, evidence text and file contents.

### Assign methods to stages

Keep the nine roles and 21 portable skills. Give each stage an objective, inputs, a specific deliverable and one observable check. For a web checkout, `design-quality` can supply interaction states, `frontend-engineering` can implement them and `project-verification` can drive the failed-payment and retry journeys. One builder may use multiple methods. Keep the final reviewer independent.

The [offline routing evaluation](CAPABILITIES.md#check-routing-offline) separates omissions from unwanted triggers. A claim pins hashes for the actual skill entrypoints, including project customizations. Later native handoffs flag changed entrypoints. Test artifact quality separately on unseen tasks. [Agent Skills](https://agentskills.io/skill-creation/optimizing-descriptions) recommends near-miss cases. A deterministic matcher and a model choosing a skill need different tests.

The [SkillsBench study](https://arxiv.org/html/2602.12670v4) observed lower outcomes on 13 of 87 tasks with skills. [Cheng et al., table 7](https://arxiv.org/html/2610.08875v2) examined 41 multi-skill cases from the same benchmark. The GPT + Codex condition reached 52.03% with a flat list, 55.28% with stage objectives and 58.54% with artifact dependencies. The plans were manually authored. These preprints motivate a local comparison and share benchmark data. They cannot establish a benefit from adding workers.

### Verify each outcome

In native plans `evidence_mode` defaults to `summary` for compatibility. Choose `criteria` for a pass that requires an independent observation per numbered item. A rejection can describe a single blocker. `unmapped_criteria` shows items without separate observations. Review text is a human or agent attestation. Executable project checks and the fresh audit remain required for write delivery.

For unattended `--quality max`, [QualityGate](../codex_team/quality.py) maps each writer acceptance item to a one-based ID such as `backend/orders#2`. Three independent lanes design checks against the baseline. Additional lanes cover missing items in groups of up to eight, subject to the existing budgets. Cached evidence must match the check and commit. Earlier target-only plans can be mapped automatically only when each target has one acceptance item. For an ambiguous legacy plan, obtain new mapped probes before accepting the work. Overlapping unordered writers produce an early warning and retain the existing reconciliation path.

Inspect the commands and observations even with complete ID coverage. In the bundled reconciliation example, two equal ledger totals can conceal a duplicate and a missing ID. The calculator correctly exits zero and returns `unmatched`. A driver checking successful reconciliation must assert the status and record identities. [Anthropic's evaluation guide](https://www.anthropic.com/research/demystifying-evals-for-ai-agents) explains the distinction between an agent's report and the resulting state.

Trial six slots only on graphs with enough independent work. Reserve host headroom for review when submissions accumulate. Compare a fixed four-author policy, four authors with earlier review and six authors with earlier review. Hold the model profile, task graph, check commands and retry limits fixed. Vary one factor at a time. Stop increasing capacity when an extra worker increases review delay, conflict repairs or quota failures enough to erase the gain. Try parallelizing independent checks in isolated snapshots before overlapping any commands with shared outputs. Preserve the order of the project's configured commands.

### Evaluation and adoption

| Workload | Comparison and failure to detect |
| --- | --- |
| Small coupled bug | One builder plus review against a forced split. Reject a fix that only makes the smoke test pass. |
| Wide research | Independent source questions with a shared bibliography. Check direct claim support, duplicate citations and missing contradictory evidence. |
| Schema → API + client → journey | Compare precise dependencies with a stream barrier. Seed a field rename that passes isolated checks but breaks the consumer. |
| Parallel repairs | Interrupt after integration and before receipt, change a read result and resume. Check one committed effect, current handoffs and a fresh audit. |
| Skills | Compare explicit methods, automatic routing and staged handoffs on the same held-out cases. Count false triggers, omissions and actual artifact correctness. |

Freeze tasks, external acceptance cases, allowed tools and budgets before each comparison. Randomize strategy order, use isolated checkouts and fresh independent graders, and retain every failed or timed-out run. Repeat **generation** across matched briefs. [The benchmark command](../README.md#verify-the-real-product) replays cases on frozen artifacts. Repeated scoring of one artifact measures grader stability.

Report accepted outcomes per total wall hour, first-pass acceptance, escaped defects, repairs, conflicts, p50 and p95 time to acceptance, and observed tokens per accepted outcome including failed attempts. Show paired differences and uncertainty by workload. Treat small samples as pilots. Promote a change only if quality and safety gates hold, time improves reproducibly and measured resource use fits the agreed budget. Keep the earlier policy available for rollback.

This approach reconciles mixed evidence. [Scaling Agent Systems](https://arxiv.org/abs/2512.08296) found that results vary across task structures. [Anthropic's research system](https://www.anthropic.com/research/multi-agent-research-system) benefits from parallel search with separate contexts. [When Agents Coordinate](https://arxiv.org/abs/2608.16801) reports that shared files can reduce repetitive communication or add overhead depending on the work. [ParallACT](https://arxiv.org/abs/2611.00314) found joint failures with decentralized coding agents. Those settings differ from this coordinator. Use them to design tests, then choose the policy using accepted work on the target project.
