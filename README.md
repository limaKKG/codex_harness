# Codex Team

Codex Team coordinates a local product and engineering team inside Codex, Claude Code or Antigravity. Your current chat is the coordinator. It delegates scoped work through the host’s native subagent tools, while a local ledger preserves tasks, ownership, decisions, evidence and the reviewed delivery branch.

For a goal that needs ongoing coordination, [SOTA mode](docs/SOTA.md) runs a separate local Codex controller. Each product area has a manager who proposes and prioritizes work, coordinates dependencies and checks the integrated result for gaps. The teams can start the next round themselves.

## Install into a project

Requires Python 3.11+, Git, and a signed-in Codex, Claude Code or Antigravity host for agent work. Clone or extract Codex Team into a directory outside the project you want to develop. Keep the project’s input files in a Git commit before starting implementation.

```bash
git clone https://github.com/limaKKG/codex_harness.git /path/to/codex_harness
cd /path/to/codex_harness
./team -C /path/to/project install --host both
cd /path/to/project
./.codex-team/bin/team doctor --native
```

Use `--host codex`, `--host claude` or `--host antigravity` for one host. The default `both` installs Codex and Claude Code. Choose `--host all` for all three. For a local update, run the same installer with `--upgrade`. Installation preserves project configuration, custom role files and manually edited skill content, and reports files that need attention. It adds missing native settings and registrations. Existing disabled-agent settings and model choices remain authoritative.

Open the project in a fresh host session after installation. Restart the host when role or skill discovery is cached. In Codex invoke `$product-team`. In Claude Code invoke `/product-team`. Give the skill the outcome, constraints and relevant files, for example:

> Use product-team to implement the API and ML scoring feature. Activate backend and ML work. Run independent acceptance checks and deliver a reviewed local branch.

The coordinator spawns real children using the host’s delegation tools, so their activity appears in its subagent UI. When a custom role selector is available it selects the installed role. A host that exposes only named delegation receives the corresponding role instructions in the child’s prompt. Role definitions become active when the host invokes them.

## Let the harness choose

Automatic model selection and task-weighted scheduling are on by default. In chat, give the product-team skill the outcome. It asks the active host to start independent assignments and refill free slots. The native CLI can also open the ledger with just a brief.

```bash
./.codex-team/bin/team work start "Investigate the import errors, fix them and verify recovery"
```

Use `./team` in this repository. A single managed host is selected automatically. With multiple hosts or no installation the CLI defaults to Codex. Use `--provider antigravity` or `--provider claude` to select another host in a shared project. The ledger records the work. The active chat launches the agents.

[Model selection](docs/ADAPTIVE.md) reads the Codex or Antigravity catalog once per new run. New compatible Astra releases can be selected automatically. Antigravity prefers a listed Harmony model for deeper sessions. Claude Code uses its installed role settings. Use `--model-profile host` to leave all native model choices to the host.

[Parallel scheduling](docs/ORCHESTRATION.md#automatic-parallelism) accounts for dependencies, shared resources and task complexity. Standard capacity fits up to four simple reads or two ordinary writers. Maximum quality doubles the ceiling. Host slots and account limits still apply. Explicit settings take precedence and saved runs keep their choices.

## Domain skills

For web work, try “$product-team Build a Next.js landing page and test it in the browser.” The planner selects design, frontend and verification methods. Check [web UI delivery](docs/WEB-QUALITY.md) for component selection, React performance diagnosis and browser evidence. Playwright MCP is optional. The shipped state helper works with an existing Node Playwright driver.

For an existing web interface, use [`design-md`](skills/design-md/SKILL.md) to trace the theme, typography and spacing into a reusable `DESIGN.md`. Use [`stitch-ui`](skills/stitch-ui/SKILL.md) to implement a supplied Google Stitch export and compare corresponding elements in a browser. Both work from local files. See [examples and limits](docs/WEB-QUALITY.md#from-design-files-to-working-ui).

The library contains 21 skills, including workflows for interface design, frontend/mobile/backend engineering, DevOps, security, NLP, computer vision, ML systems, market research, product discovery, go-to-market, management accounting, finance and quantitative/HFT research. The planner selects methods per task for the existing nine roles. A named method such as `$project-verification` in acceptance can supplement a title match. Workers load detailed references as needed. [Check routing offline](docs/CAPABILITIES.md#check-routing-offline) with `./team capabilities --evaluate docs/experiments/skills.json` in this checkout.

```bash
./.codex-team/bin/team capabilities
./.codex-team/bin/team capabilities nlp-engineering --json
./.codex-team/bin/team capabilities --for "Size the market and compare competitors" --json
```

For a product decision, try “$product-team Should we build this feature? Check buyer evidence, compare competitors and forecast the break-even price.” In Claude Code use `/product-team`. See [product examples, calculators and benchmark](docs/PRODUCT-RESEARCH.md). Check the selected methods at planning time. An optional task `skills` list replaces automatic selection and `[]` disables it for that task.

You can also request a domain directly. “Use quant-trading to review this HFT experiment” or “Use frontend-engineering and design-quality to implement this flow.” The coordinator passes selected skill paths and acceptance to native workers, then uses the existing independent review and repair loop. See the [skill catalog and extension guide](docs/CAPABILITIES.md), [primary-source research](docs/CAPABILITY-SOURCES.md) and [verification record](docs/VERIFICATION.md). Skill files supply guidance; they do not prove installed tools, completed experiments or universal performance gains.

## Scope and parallel work

A focused change needs a builder and an independent reviewer. Keep a small, tightly coupled component with one builder; parallel ownership needs a concrete benefit. Larger work can activate research, architecture, backend, web, mobile, ML, mathematics, design, product, growth, finance, security, platform or legal work according to the requested outcome. Stream leads return concrete contracts and tasks. Independent owners work in separate Git worktrees, and successful integration unlocks dependent work.

The native workflow uses `team_researcher`, `team_architect`, `team_builder`, `team_reviewer`, `team_verifier`, `team_product`, `team_designer`, `team_analyst` and `team_scientist` in Codex. Claude Code and Antigravity use the corresponding `team-researcher` names. The project roster supplies narrower specialist remits. Native concurrency follows both the project’s configured limit and the actual host’s capacity.

For a run with two free host slots, use `./.codex-team/bin/team work show RUN --compact --host-slots 2`. The same option works on `work plan`. Read `dispatch.integrate` for approved tasks, `dispatch.review` for submissions without a recorded reviewer and `dispatch.recommend` for eligible new assignments. The board favors longer dependency chains and preserves the full `ready` list in plan order. Refresh after each change. Only a claim assigns work. The host starts the agents.

Use `--host-slots 2 --reserve-review 1` to leave room for one reviewer when a submission needs one. Record `work review-start` when assigning the reviewer. Two authors can still start if no submission is waiting. For tasks sharing a device, port or test account, add the same `"resources":["phone-lab"]` to both plan entries. Only one can hold that resource in the run until integration or retry. This leaves unrelated tasks eligible.

**For up to 100 workers**, ask the coordinator to review independent modules in parallel and combine the findings. To make that capacity available every time, set `max_parallel = 100` and `max_tasks = 110` under `[run]` in `.codex-team/team.toml`. Leave `parallel` unset or set it to `"auto"`. The scheduler can then recommend 100 lightweight reads on a sufficiently large host. With six free host slots it recommends at most six. For a single run, use `--max-parallel 100 --max-tasks 110`.

For a separate Codex process that launches workers itself, use [direct batches and capacity limits](docs/ORCHESTRATION.md#running-up-to-100-workers). Run a read-only list with `team run --batch batch.json --plan 'Review each listed module'` or let the controller plan from a brief. Increasing parallelism leaves task, turn and token budgets unchanged.

For a project default, edit `parallel` in the existing `[run]` table in `.codex-team/team.toml`. It applies to both modes. In Codex, the installer adds `max_threads = 4` under `[agents]` only when neither that legacy key nor `max_concurrent_threads_per_session` is present in `.codex/config.toml`. Adjust the existing setting if needed. [Host concurrency](https://learn.chatgpt.com/docs/agent-configuration/subagents) and the [scheduling experiments and LangGraph comparison](docs/ORCHESTRATION.md) explain the tradeoffs.

Ask Codex directly to use a role, for example “Use `team_designer` for the mobile checkout and `team_builder` for implementation.” Claude also supports `@agent-team-designer`. Role mentions and skill invocation differ by host; the [specialist guide](docs/SPECIALISTS.md) gives verified syntax and shows how to add project roles. Reuse existing roles with narrow task packets before introducing a new persona.

Extra verification lanes should investigate different failure hypotheses. Reproduced defects, relevant checks, runtime journeys and inspectable artifacts provide the acceptance evidence. Consequential design decisions can receive a focused independent challenge before implementation. The [November research record](docs/RESEARCH-2026-11.md) explains the upstream methods and their limits.

## Durable work and delivery

Below, `team` means `./.codex-team/bin/team` in the original project. The skill drives these commands while the host runs its agents.

| Operation | Command |
| --- | --- |
| Start a native ledger | `team work start --provider codex --brief 'The agreed outcome and constraints'` |
| Continue in Claude Code | Use `--provider claude` when starting from that host |
| Continue in Antigravity | Use `--provider antigravity`. Inspect an optional CLI session with `team work launch RUN --preview` |
| Inspect tasks, ready work, notes and inputs | `team work show RUN` |
| Reserve available review capacity in the next recommendation | `team work show RUN --compact --host-slots 2 --reserve-review 1` |
| Claim a task and send each guide once | `team work claim RUN TASK --agent HOST_ID --briefing` |
| Record a reviewer starting work | `team work review-start RUN TASK --agent REVIEWER_ID --submission TOKEN` |
| Inspect timing, review queues and shared resources | `team work metrics RUN` |
| Append tasks discovered during research | `team work plan RUN --file NEW_TASKS.json --extend` |
| Inspect a saved run after reopening the chat | `team resume RUN` |
| Save a handoff or decision | `team work note RUN --agent HOST_ID --text 'Evidence and next action'` |
| Record a question | Add `--question` to the note command |
| Answer in the same run | `team answer RUN 'Your decision'` |
| Record web evidence | `team sources add RUN --file /path/to/source-packet.json` |
| Inspect the bibliography | `team sources show RUN` |
| Run configured acceptance commands | `team work check RUN` |
| Apply the accepted branch to the original checkout | `team apply RUN` |

For native runs, `resume` displays the saved board. The coordinator resumes available native children or gives the saved assignment to a replacement after stopping its prior owner. The ledger retains completed work, questions, source packets and the current next action across chat turns and context compaction.

The current host executes the reasoning and delegation loop. The ledger enforces workflow transitions and preserves state; it does not wake a closed chat or schedule inference independently. For long-running work in supported Codex hosts, start `/goal` and give it the outcome, constraints, acceptance criteria and instruction to use product-team. Host Goal mode supplies continuation. The separate `team run` controller owns its own model loop. [Codex long-running work](https://learn.chatgpt.com/docs/long-running-work)

Research can uncover implementation work after the original plan has started. Use `work plan --extend` with new task IDs in the same run. The ledger validates the combined dependency graph and file ownership, preserves existing assignments and completed evidence, and counts discovered tasks against the run’s `max_tasks` budget. New tasks can depend on existing research or implementation tasks. After extending, complete the added work and rerun acceptance before delivery.

The full [native workflow](codex_team/resources/product-team/references/native.md) describes planning, claiming with the host’s actual agent ID, task packets, submission tokens, review, repair and final audit. Writers own specific paths. Submission seals a candidate commit and creates a clean review checkout. Independent review approves that submission, integration produces a delivery revision, and configured checks run in a fresh retained audit snapshot. Give the independent final auditor the returned `audit_cwd` and preserve its tested files, including build outputs. If inspection changes them, rerun checks before finishing. Completion checks the exact SHA, current acceptance commands, runtime tree and unresolved questions.

The original checkout stays at its starting revision while work proceeds on the delivery branch. `team apply RUN` fast-forwards a clean checkout at the recorded base. Native IDs and model names are supplied host identities recorded in the ledger. The host supplies live execution status and any usage measurements it exposes.

To pass a reviewed schema to a downstream task, add `--artifact api/schema.json` to `work submit`. The next dependent claim returns `dependency_handoffs` with the candidate, integrated revision, file digest and any changes at its base. To require a separate observation per acceptance item, set `"evidence_mode":"criteria"` on the task. The reviewer supplies `--criterion 1 'Observed HTTP 200 on valid input'` and repeats it for each item. See the [worked example](docs/ORCHESTRATION.md#one-contract-two-consumers).

Native acceptance commands become required when configured at run start or first executed later. Additional checks can be added while preserving the existing commands and their order. Replacing a valid failing check with a weaker command is rejected. This pins command arguments, not the semantics of project test code; reviewers still need to inspect changes to that code.

## Project knowledge and research

Keep `AGENTS.md` a concise map to the project’s architecture, entry points, commands, ownership and detailed references. The installer creates a starter guide when the standard root guides are absent. Claude receives an import of the active project guide through its project instructions.

```bash
./.codex-team/bin/team context
./.codex-team/bin/team guide --check
./.codex-team/bin/team context --refresh
```

`context` discovers project references, candidate check commands, configured checks and source fingerprint changes. Candidate commands still need execution before they become trusted acceptance gates. `guide --check` checks local guide links and reports changed context sources. Refresh the fingerprint after reviewing the project’s durable knowledge. `guide --sync` updates the managed guide section while preserving surrounding author text.

Each run pins the active root `AGENTS.override.md` or `AGENTS.md`, including current uncommitted instruction edits. Task packets add applicable component guides from their Git base. Implementation worktrees start from committed project code.

Research agents use the current host’s web tools or connected sources. Source packets contain the research question, queries, claims, URLs, source kind, access status and relevant dates, versions and limitations. The ledger records their author and digest. These are attributed research handoffs. A source marked as a snippet or unavailable retains that access limit. See the [research workflow](codex_team/resources/product-team/references/research.md).

## Verify the real product

Use `$design-quality` in Codex or `/design-quality` in Claude for UX/UI work. The existing designer, builder and reviewer establish the design contract, inspect rendered states at relevant sizes, exercise the actual journeys and repeat repairs in the same run. Build success and visual acceptance are assessed separately. Missing required browser/device evidence remains unverified. A consequential choice can use the bounded [consultation workflow](codex_team/resources/product-team/references/consultation.md): independent proposals, one challenge round and a decision preserving evidence and dissent.

Invoke `$project-verification` in Codex or `/project-verification` in Claude Code to establish or maintain the project’s verification workflow. It reads the real app and existing drivers, then maintains `.codex-team/verification.json` and a feature map in `.codex-team/feature-map.md` or the project’s established documentation.

The feature map connects a user-facing feature to its entry point, launch and readiness, preconditions, navigation or selectors, expected outcome, failure/recovery behavior and evidence. This follows Lauren Tan’s runtime verification approach. Reusable drivers make the evidence repeatable, and recurring demonstrated mistakes can become executable project checks. [Research and source comparisons](docs/RESEARCH-2026-11.md)

Run an established profile with:

```bash
./.codex-team/bin/team verify --profile .codex-team/verification.json
```

A profile supplies a name, surface and journey argument arrays. It can also name a local server start command, a loopback readiness URL and source paths. Each journey can require evidence files written beneath its `CODEX_TEAM_ARTIFACTS` directory. The runner preserves logs and hashed evidence, checks source preservation, and stops the service process group it started. A health response establishes readiness. Browser or mobile acceptance also requires the actual UI journey and inspection of its captured artifacts. Commands run under the caller’s environment and permissions.

For example, this profile checks that the version command in the Codex Team source repository exits successfully. Product acceptance drivers should also assert meaningful payloads and side effects.

```json
{
  "name": "Codex Team CLI",
  "surface": "cli",
  "source_paths": ["team", "codex_team"],
  "journeys": [
    {
      "id": "version",
      "title": "CLI exit-code smoke check",
      "argv": ["python3", "-B", "team", "--version"],
      "expected_exit": 0,
      "evidence": []
    }
  ]
}
```

Use `team benchmark` for a frozen comparison against independent executable acceptance cases stored outside the candidate project:

```bash
./.codex-team/bin/team benchmark --spec /path/outside-project/acceptance.json \
  --baseline BASE_SHA --candidate CANDIDATE_SHA --repeat 3 --output /tmp/team-comparison.json
```

The specification contains `name` and `cases`. Each case has an `id`, an `argv` array pointing to its acceptance command and an optional `expected_exit`. Declare absolute external driver files in optional `inputs`, for example `"inputs": ["/path/outside-project/check_export.py"]`. The runner retains byte snapshots and hashes, executes the original command paths, and checks originals and snapshots before and after each case. Changed inputs stop the comparison. Absolute external file operands after the executable must be declared. An inline `python -c` driver is captured by the specification’s JSON content. The fingerprint covers these explicit inputs. Interpreter installations, undeclared imports and network data retain their own environment assumptions.

The runner resolves both commits, executes cases in detached checkouts, records repetitions and compares outcomes and duration. Optional `mutants` name deliberately broken revisions to test whether the acceptance checks catch the intended defect. Mutation evidence requires a behavioral failure; syntax and import failures are ineligible. A workflow comparison also needs the same brief, tooling, model budget and independent review. See the [verification workflow](codex_team/resources/product-team/references/verification.md).

### Compare harness changes

Use [the improvement workflow](docs/IMPROVEMENT.md) when you want to decide which revision to build on. Add `--gate improvement` to a development benchmark. The candidate must gain passes on at least two distinct cases, lose none and have no inconclusive runs on either side. An unchanged failure can remain. Report a confirmed behavioral failure with `CODEX_TEAM_REGRESSION` on its own line and exit 1.

The JSON field `improvement.next_incumbent` recommends a commit. No branch moves. Keep a separate set of unseen tasks for the final comparison. Without the flag, the usual requirement to pass every candidate case still applies.

## Research and architecture tools

The installed `research-lab` skill and native `team_scientist` role handle literature-grounded ML hypotheses, training and experiments when the task needs them. The optional OpenResearch adapter keeps experiment infrastructure behind the native worker, with the same task ID, source packets and independent review. Its engine runs locally without opening another UI. Setup and engine-build requirements are described in [integrations](docs/INTEGRATIONS.md).

```bash
./.codex-team/bin/team research setup --engine
./.codex-team/bin/team research start --revision HEAD
./.codex-team/bin/team research status
```

Plain `research setup` installs only the literature CLI. Engine setup builds the pinned backend with its agent-management startup disabled. The scientist creates a bounded experiment, records its code and data provenance, and has an independent verifier assess the result. Ordinary installation requires neither Rust nor Node.js.

Use `$architecture-docs` in Codex or `/architecture-docs` in Claude to document a new service or maintain changed boundaries. It keeps editable Mermaid diagrams, proposed/accepted decisions and source references in `docs/architecture/architecture.json`. Pele renders a local HTML view and Markdown overview:

```bash
./.codex-team/bin/team architecture setup
./.codex-team/bin/team architecture init
./.codex-team/bin/team architecture render
./.codex-team/bin/team architecture check
```

Run `init` only for a project without an architecture model. Replace its illustrative scaffold with actual components before treating it as a service plan. `setup` installs pinned `pele@1.13.0` locally and requires Node.js 20+ and npm; rendering uses no hosted service. `check` detects source, renderer and generated-output drift. Independent review still needs to verify that the diagram accurately describes the implementation.

The harness's own [architecture overview](docs/architecture/site/overview.md) and [local HTML view](docs/architecture/site/index.html) demonstrate this workflow. Proposed designs remain visibly marked until the relevant decision is made. This lets you inspect what the team plans to build while independent work continues.

## Models and project settings

The defaults are `model_profile = "auto"` at the top level and `parallel = "auto"` under `[run]`. The installer preserves explicit project settings. To return a pinned project to automatic routing, set `model_profile = "auto"` above the first table in `.codex-team/team.toml` and upgrade its managed roles. Remove a numeric `parallel` setting to restore automatic scheduling, or move its value to `max_parallel` to keep that ceiling. The separate `profile` setting under `[run]` selects work streams.

```bash
./team -C /path/to/project install --host all --upgrade
./team -C /path/to/project doctor --native --provider codex
./team -C /path/to/project doctor --provider antigravity
```

For per-task selection with pinned versions, enable [adaptive routing](docs/ADAPTIVE.md#decision-table) in the target project.

```bash
./team -C /path/to/project install --host codex --model-profile adaptive --upgrade
./team -C /path/to/project doctor --native
./team -C /path/to/project doctor
```

Open a fresh Codex chat and give `$product-team` the outcome. The coordinator classifies each assignment. Sol 6.2 handles routine work and implementation, Terra 6.1 handles visual inspection, and Astra 6.3 handles reviews, research and final audit. Risk and failed attempts raise the requested effort. Use `work show RUN --compact` for a short status update. The [measurements](docs/ADAPTIVE.md#measurements-and-limits) separate smaller context from actual model usage. Native execution depends on the host’s delegation controls.

For the existing fixed split between Astra and Sol, use this command instead. All three Codex profiles work for new projects and managed upgrades.

```bash
./team -C /path/to/project install --host codex --model-profile split --upgrade
./team -C /path/to/project doctor --native
./team -C /path/to/project doctor
```

Open a fresh project session. Ask `$product-team` to delegate the work and give it the outcome. For example, “Normalize yesterday’s service logs, research the timeout cause, implement the fix and have an independent reviewer verify it.”

| Work | Native Codex roles | Split profile |
| --- | --- | --- |
| Research, difficult diagnosis, architecture, independent review and final audit | `team_researcher`, `team_scientist`, `team_architect`, `team_reviewer` | `gpt-6.3-astra` · `xhigh` |
| Code and fixes | `team_builder` | `gpt-6.2-sol` · `medium` |
| Log normalization, extraction and summaries | `team_analyst` | `gpt-6.2-sol` · `low` |
| Routine checks, product and design tasks | `team_verifier`, `team_product`, `team_designer` | `gpt-6.2-sol` · `medium` |

The installer saves `model_profile = "split"` at the top level of `.codex-team/team.toml`. It applies to Codex subagents and the unattended Codex controller. The main conversation keeps its model. Omitting the setting selects automatic routing. Claude Code keeps its own models and overrides.

To use Max on the deep tier, set `effort = "max"` under `[models.deep]` in the same project file, then repeat the install command. In split mode the first candidate is pinned. The controller checks each model and effort against its catalog and reports unsupported choices. A `[native.codex.TIER]` override takes precedence for native agents. Check the installed files after upgrades that preserve manual edits.

`doctor --native` compares the profile with local role definitions. `doctor` checks the controller’s live catalog. Neither performs inference. The [specialist guide](docs/SPECIALISTS.md) explains how the host selects models, how the controller routes retries and how to inspect what ran.

Edit `.codex-team/team.toml` for accepted commands and concurrency.

```toml
[run]
max_parallel = 4
max_revisions = 2
checks = [["python3", "-B", "-m", "unittest", "discover"]]
```

The automatic and adaptive profiles use [eight tiers](docs/ADAPTIVE.md#decision-table). The split profile uses `fast`, `standard`, `code` and `deep`. Claude role defaults use Haiku for bounded analysis, Sonnet for implementation and research, and Opus for architecture and review. Apply native overrides when installing or upgrading.

```toml
[native.codex.code]
model = "gpt-6.1-terra"
effort = "medium"

[native.claude.code]
model = "sonnet"
effort = "medium"
```

## Unattended controller

To let product managers commission new work until the goal passes review, start [a SOTA run](docs/SOTA.md). Give it an outcome and acceptance criteria. For example, on a large application with ten distinct areas and capacity for up to 24 active turns, use

```bash
./.codex-team/bin/team run --sota --teams 10 --parallel 24 --background --file ./goal.md
./.codex-team/bin/team status RUN --json
```

Omit `--teams` and `--parallel` for automatic sizing. SOTA defaults to 48 scheduling units, eight waves, 80 assignments, 320 turns and four million reported tokens. Active turns can exceed the token limit. Use `team pause RUN` and `team resume RUN --background` to continue the same project. Background work needs the local machine and controller to stay running. The default result is a reviewed local branch. Publishing requires explicit `--release`, configured commands and executable verification.

For a requested background job, `team run` starts the separate Codex app-server controller with automatic models and parallelism. The second example adds intensive verification and limits the eligible streams.

```bash
./.codex-team/bin/team run "Investigate the import errors, fix them and verify recovery"
./.codex-team/bin/team run --quality max --streams backend,ml --file /path/to/brief.md
```

This mode owns its inference loop, model catalog routing, scheduling and retries. Its `--quality max` preset adds independent executable QA, calibrated regression probes, scoped repairs and an audit of the integrated commit. Each writer acceptance item must map to an executable check. An independent auditor checks whether those assertions actually cover the requirements. Outside SOTA mode, the preset defaults to eight units of capacity, 28 tasks, 100 turns, 3.5 million reported tokens and four repair rounds. Project settings and explicit CLI flags take precedence. The token limit gates new turns using reported usage, so active turns can exceed it.

For a large job where the controller should choose how to split the work, set the limits on the brief.

```bash
./.codex-team/bin/team run --max-parallel 100 --max-tasks 110 --max-turns 240 --file /path/to/brief.md
```

The planner sees the available capacity and can choose fewer workers. For a fixed assignment list, see the [batch format and example](docs/ORCHESTRATION.md#direct-controller-batch).

Unattended tasks refill slots as dependencies integrate. Repairs retain dependency order, update the evidence that downstream tasks receive and recheck affected reads on the final revision. An intermediate read may run twice when a dependent repair advances the revision. Existing budgets still apply.

Configure the actual product checks for unattended acceptance. They rerun in a fresh retained snapshot and share generated outputs within the batch; include required dependency setup. The auditor inspects that tested snapshot. Standard controller mode without configured checks relies on model review and does not supply the executable evidence of the max-quality path.

Independent QA in `--quality max` keeps both passing and failing results for an unchanged check on the same commit. A code fix on a new commit gets a fresh check. Timeouts, sandbox errors and interruptions share a limit of two launches per check across ordinary resumes. If QA stops because a check could not run, inspect the log, fix the environment and use `team resume RUN --retry-qa`. This reopens unavailable checks for a failed or paused run. It preserves completed failures and the frozen plan. See [recovery and measured limits](docs/VERIFICATION.md#independent-qa-recovery).

An interactive controller run can wait for an answer in the same terminal. In non-interactive mode exit 20 identifies a saved decision checkpoint. `team answer RUN TEXT` continues it, and `team resume RUN` continues an interrupted controller run. Explicitly configured `run.release` commands execute after acceptance when the run includes `--release`. They run in the accepted detached snapshot with its verified build outputs. Use `CODEX_TEAM_DELIVERY_BRANCH` and `CODEX_TEAM_DELIVERY_COMMIT` when a release script needs delivery identity. Completed release stages retain their receipts and workspace across resume; interrupted external effects require inspection before retry.

## Observe, package and validate

Every Codex Team release requires a [comparison against the previous tag](docs/RELEASE.md) on development and independent coding tasks. Maintainers use `team release-check --baseline TAG --candidate HEAD --evidence /absolute/path/to/evidence.json --package` to build the release archive after validation. The offline `package` command below remains available for development. Projects using the harness keep their own release process.

The optional `work claim --briefing` format puts guide text in `instructions` once and keeps guide digests, task scope, skills and dependency handoffs. The original claim format remains the default. In the [coding pilot](docs/VERIFICATION.md#version-0150-coding-experiment), workers used fewer tokens overall and took slightly longer. Small packets without guides can grow.

```bash
./.codex-team/bin/team dashboard
./.codex-team/bin/team trace RUN > /tmp/team-trace.jsonl
./.codex-team/bin/team trace RUN --format chrome > /tmp/team-trace.json
```

The local dashboard at `127.0.0.1:8765` shows the recorded task board, phases, agents, reviews, check receipts and timeline. The host’s subagent UI shows native live activity. `team status RUN` identifies the durable SQLite state, worktrees, report and artifacts. State defaults to `~/.local/state/codex-team`, with `XDG_STATE_HOME` and `CODEX_TEAM_STATE` overrides. Detailed controller tool excerpts require `run --trace-content` and `trace --details` or `dashboard --details` when reading them.

```bash
./team package --output dist/local-preview.tar.gz
python3 -m unittest discover -s tests -v
```

The extracted archive includes the launcher and installers for reuse in another local repository. The native Codex fixture completed its independent final audit in 458.39 seconds. Independent acceptance scored the candidate 58/58 and the base 6/58. Two repeated passes reproduced 116/116 and 12/116 respectively. The checks caught each of five behavioral mutants twice, while an unchanged control survived. Syntax and import failures were excluded from mutation evidence.

The single-agent comparison also passed 58/58 in 153.72 seconds on the same brief and model. The four-worker workflow added independent review evidence and took about three times as long on this small fixture. This supports selective staffing; it does not demonstrate a team quality advantage. Claude discovered the installed native roles, while a real Claude inference run awaits login on this machine. Measurements and their limits are recorded in [verification](docs/VERIFICATION.md).
