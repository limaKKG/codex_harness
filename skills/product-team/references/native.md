# Native orchestration

Use the launcher from the original project root. Below, `team` means `./.codex-team/bin/team`. The ledger manages Git worktrees, task ownership, review and acceptance. The host manages the actual subagents and their live activity. Agent IDs supplied to the ledger should be the real IDs returned by the host. They are recorded identities, not authenticated identities or process heartbeats.

The native reasoning and delegation loop runs in the active host. The ledger does not wake a closed chat or schedule model turns by itself. When the operator explicitly requests host Goal mode, retain the same ledger through its continuations and finish only after the original outcomes pass. Otherwise continue within the active turn, persist the next action before interruption, and resume through the same run. An explicitly unattended `team run` uses the separate app-server loop.

## Start or resume

Read `team list` first when continuing work. Use `team work show RUN` for the brief, pinned project guide, task graph, questions, input, sources and current checks. Resume the same native agents where the host supports it, or explicitly retry an interrupted task after stopping its prior owner. Never start the app-server controller to resume a native run.

For new work, run `team work start --provider codex --brief 'the accepted scope and outcome'`. Use `--provider claude` in Claude Code. A committed Git baseline is required. Current uncommitted project instructions are pinned, while implementation starts from committed HEAD. Incorporate pre-existing code edits only with a deliberate snapshot agreed with the user.

Write a plan in run scratch, then `team work plan RUN --file PLAN.json`. Use this schema.

```json
{"tasks":[{"id":"backend","role":"team_builder","title":"Implement the API contract","mode":"write","paths":["src/api"],"depends_on":[],"acceptance":["The specified valid and invalid requests return the agreed status and payload."]}]}
```

Only when Codex returns `audit_route`, add `purpose` and `complexity` to each task. Choose `routine` for mechanical extraction, `visual` for screenshot or browser inspection, `implementation` for code, `research` for evidence synthesis, `diagnosis` for root cause work, `review` for evaluation and `specialist` for other role work. Choose `normal` for bounded changes, `complex` for difficult reasoning or cross-component uncertainty and `critical` when an error would cause serious harm or be difficult to reverse. Omitted values use title and role heuristics and normal complexity. Avoid splitting trivial work just to select a cheaper model.

Use `team work plan RUN --file PLAN.json --compact` and `team work show RUN --compact` to refresh dispatch state cheaply. Read full status at resume, for changed requirements, customized roles, evidence or missing context. Read the actual claim and review packets before each handoff.

The start response includes `suggested_skills` for the overall brief. Describe the actual deliverable in each title. The plan matches the title and adds recognized positive `$skill-name` mentions from acceptance. If the title has no matches, it also infers methods from acceptance keywords. A single unmatched task can inherit brief suggestions. Check the returned board before claiming. A task may supply `"skills":["market-research","product-discovery"]` to replace inference or `"skills":[]` to disable it. Only canonical names from the installed catalog are valid. If necessary submit a corrected plan before the first claim.

Claims and sealed submissions return `skill_guidance`. Send these entries to each relevant worker and independent reviewer, including the absolute `path` and `root` for resolving references and scripts. Follow the project’s own installed guidance when present. Ensure the files are readable before use. Selection records what was assigned. Verify use from the work and evidence. Never start a nested orchestration loop from a selected method.

Use `mode: read` for research and analysis. Its `paths` identify relevant component guidance and may be empty. Roles identify remits, not an instruction to spawn the whole roster. Overlapping writers require an ordered dependency. After the first claim existing assignments are frozen. When research or user steering reveals additional work, use `team work plan RUN --file NEW_TASKS.json --extend`. Supply only new task IDs, with dependencies on the existing work where needed. The combined graph, ownership and task budget are validated, while existing submissions and reviews remain intact. Use `work repair` for a focused failed-check or audit repair.

## Dispatch and handoff

Spawn a named native subagent for a ready task. If the host returns an ID before the worker has its task packet, start it with the assignment to await that packet. Claim with `team work claim RUN TASK --agent HOST_ID`, then send the returned cwd, task, pinned/scoped guidance and relevant prior handoffs to that subagent. Include `--model ACTUAL_MODEL` only when known. The returned cwd is the sole writer workspace. Keep the absolute launcher path or use `team -C ORIGINAL_REPO` when calling the ledger from another cwd.

Codex custom roles are `team_builder`, `team_reviewer`, `team_researcher`, `team_verifier`, `team_architect`, `team_product`, `team_designer`, `team_analyst` and `team_scientist`. For named delegation, include the instructions from `.codex/agents/ROLE.toml` in the packet. In the harness source checkout use `codex_team/resources/native_roles.toml`.

For adaptive Codex, read the current task’s `model_plan.work` before spawning, `model_plan.review` before independent review and `audit_route` for a separate final auditor. Check the available models and efforts. For managed roles prefer fresh named delegation with explicit `model` and `reasoning_effort` from that assignment and `fork_turns="none"` where supported. Pass the role instructions, scoped packet and relevant evidence instead of the full history. Installed managed role settings are static defaults. Preserve deliberate overrides. Inspect custom, invalid or drifted definitions in full status. Surface any unsupported or unconfirmed assignment, including role-only host limitations.

After rejection, inspect the updated targets. Keep the original owner for revisions. A live child may be unable to change models. If replacement is needed, stop the prior owner, preserve its findings and relevant changes, then explicitly retry and claim a fresh workspace. Never report a planned escalation as executed without host evidence.

For a split Codex run, inspect `codex_routes` in the plan or `work show` **before spawning**. Choose the role by assignment. Use `team_analyst` for log normalization and compact evidence, `team_builder` for code and repairs, `team_researcher` or `team_scientist` for investigation, and `team_reviewer` for every independent review and the separate final audit. Keep the auditor independent. For a mixed task, pass the relevant records or file paths from the analyst to the investigator.

For fixed profiles use the installed custom role when the host supports it. Its model and effort take precedence. Check drift, invalid definitions and customized registrations against the actual project files before dispatch. Preserve deliberate overrides. For a named child, use the role's installed model and effort when available, or its profile target in a source checkout with no installed definition. Check the host's available models and efforts. If full-history forks inherit settings, use a fresh child (for example `fork_turns="none"`) with explicit `model` and `reasoning_effort`, role instructions, task context and relevant handoffs. If the host cannot honor a requested route, make that limitation visible before relying on its work.

Use `--model` and `--effort` on `work claim`, `work review` and `work finish` only for fields the host actually reports. If a value becomes visible after dispatch, the same owner can supplement a missing field by repeating the claim while active. Keep unknown fields unset. Configured routes and requested spawn values alone are insufficient evidence of execution.

Claude uses the corresponding `team-builder` names from `.claude/agents/`. Ordinary subagents are sufficient. Do not require experimental Agent Teams or nested delegation. On hosts where delegation returns only after completion, let the worker claim using its exposed agent ID; otherwise use a unique task-scoped label and record that it is a label. The coordinator can reconcile its actual returned ID in a note. Report this limitation rather than inventing a live identity.

Keep independent assignments moving. Refresh `team work show RUN --compact` after each claim, submission, review, retry or integration. When host availability is known, pass `--host-slots N` to `work show` or `work plan`. Use the number of **additional** workers the host can take now, after allowing for active agents and independent reviews. Use zero when full. Omit the option for unknown availability. The value applies to this response only.

1. Process `dispatch.integrate` one at a time and refresh the board as new dependencies clear. Route conflicts and revisions to their owners.
2. Arrange an independent review for each item in `dispatch.review` that has no active reviewer. Use the actual host to check who is already reviewing. A submission frees an author slot, but its dependents wait for integration.
3. Fill available slots from `dispatch.recommend`. It favors the longest remaining queued dependency chains, ignoring descendants blocked by conflicts and keeping plan order on ties. Use the full `ready` list if measured durations, resources or deadlines favor another choice. Keep a single owner for coupled writes.
4. `dispatch.open_slots` counts free author assignments after `claimed` and `revise`. `dispatch.host_slots` records the supplied limit or null. Recommendations use the smaller known capacity. A returned revision can occupy a refilled slot. Pause new assignments when full and respect the host limit. Claims recheck the ledger under its lock. Advice creates no workers or reservations.

Relay the approved producer's revision, needed artifacts and open limitations to each dependent. Keep each handoff focused on the next observable outcome. Use native follow-up messages for substantive peer consultation. Stream leads return concise contracts and decisions; the coordinator routes them to affected workers. Persist significant context with `team work note RUN --agent HOST_ID --text TEXT`. Add `--question` for an unresolved user decision. Continue independent work and answer with `team answer RUN TEXT`, which records input in the same native run.

## Review and integrate

After a worker returns evidence, run `team work submit RUN TASK --agent HOST_ID --summary TEXT`. This seals the allowed changes and returns a candidate commit, submission token and clean review cwd. Subsequent edits to the writer workspace cannot change this candidate.

Spawn an independent reviewer with the acceptance criteria, base and candidate commits, review cwd, token and relevant evidence. After inspecting the real candidate, record `team work review RUN TASK --agent REVIEWER_ID --submission TOKEN --verdict pass --evidence TEXT`. Use `revise` for demonstrated defects or unmet acceptance. The author cannot approve its own submission. A resubmission invalidates previous reviews.

Run `team work integrate RUN TASK` only after review passes. The command serializes integration. If a merge conflicts, stop the old writer, run `team work retry RUN TASK --agent COORDINATOR`, claim again and reconstruct the change against the current delivery commit. Review the new submission. Do not resolve conflicts in the user's checkout. Task dependencies become ready after successful integration.

## Verify, repair and deliver

Configure the project's actual checks in `.codex-team/team.toml`. After all tasks integrate, run `team work check RUN`. It executes those argv commands in a fresh snapshot and returns logs, the retained `audit_cwd` and exit 1 on failure. Include dependency setup when the checks need it. Generated ignored build outputs remain in that snapshot and are hashed with its files for the final audit. Write runs cannot complete without executable configured checks. These commands run under the caller's environment and permissions; choose the project's trusted development commands.

Commands configured at run start, and additional commands first executed later, become required for that run. Add checks as scope grows while preserving the existing commands and their order. A failing command cannot be removed or replaced to obtain acceptance. Repair the implementation or a demonstrated defect in the check itself. The command list does not freeze the contents of project test files; independent review still needs to protect their meaning. A genuinely different acceptance contract belongs to a new explicitly scoped run.

For a demonstrated failure, run `team work repair RUN TASK --agent COORDINATOR --reason TEXT`. It appends a scoped repair task within the same run and enforces the revision budget. Claim, implement, independently review, integrate, and rerun checks. A final audit can use the same repair path for an observed defect. If the budget is exhausted, report the evidence and remaining defect. Never downgrade acceptance to force success.

Give a fresh auditor the exact checked SHA, returned audit snapshot, original acceptance, integration diff, read-task provenance, research packets and check receipts. Preserve the tested runtime files while auditing, and rerun `work check` if they change. Run `team work finish RUN --agent AUDITOR_ID --head CHECKED_SHA --evidence TEXT` only after that auditor accepts. The auditor must be independent of task authors and reviewers. Unresolved questions, failed checks, changed runtime files and stale SHA approvals block completion.

Report the delivery branch, commit, evidence and any limitations. `team apply RUN` can fast-forward the original clean checkout when integration is requested. `team dashboard` shows the recorded task board and timeline. Use the host's subagent panel for live execution status and native usage details. The ledger does not infer token consumption from task status.
