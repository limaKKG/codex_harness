# Unattended Codex controller

Use `./.codex-team/bin/team run --non-interactive --file BRIEF` when the user wants the separate Codex app-server workflow. These threads appear in the harness dashboard and traces. They are not native children of the current host chat.

## SOTA mode

Use `./.codex-team/bin/team run --sota --background --file BRIEF` when the user requests autonomous product teams. Include the goal, constraints and measurable completion conditions. The controller splits work by product area. Each manager proposes and prioritizes feature, implementation and verification tasks. The director coordinates interfaces and dependencies. Managers reassess the integrated branch and an independent reviewer can return gaps for another wave. Keep the same run across waves.

Leave team counts automatic unless requested. `--teams 10 --parallel 24` requests ten managers with a fixed maximum of 24 concurrent turns. Confirm the machine and provider have capacity. The SOTA defaults are 48 scheduling units, eight execution waves, 80 tasks, 320 turns and four million reported tokens. In-flight turns can exceed that budget. Respect the user's limits. Persistent work runs on the local machine and stops for decisions, failures or exhausted budgets.

Inspect `team status RUN --json` for `mission.backlog`, `mission.open`, decisions and audit evidence. Use `team pause RUN` to pause at a boundary and `team resume RUN --background` to continue. Queue answers with `team answer RUN --queue TEXT` before a detached resume. Require completion, the final audit of the accepted head and the delivery report. Publishing also requires explicit authorization, configured release commands and executable checks.

## Controller options

Select `--streams backend,ml` or a configured `--profile` to constrain staffing. Use `--quality max` for independent baseline-calibrated checks and bounded repairs. `--plan` is read-only planning or research. `--review-design` creates a design checkpoint.

For a known list in one stream, use `team run --batch batch.json --max-parallel 100 --max-tasks 100 --max-turns 120 --plan 'Review the listed modules'` for up to 100 independent reads. This starts model turns. Use a UTF-8 JSON object with `stream`, overall `acceptance` strings in an array, boolean `requires_regression` and a `tasks` array. Each task needs a unique lowercase slug `id`, a specialist `role` from `team roster`, `mode` of `read` or `write`, a `brief`, and arrays for `paths`, `depends_on` and `acceptance`. Each task can independently specify `purpose` or `complexity` using the [native planning values](native.md#start-or-resume). Use one owner per path or an explicit dependency. Omit `--plan` for writes. The saved batch replaces initial routing and lead planning. The director still evaluates delivery. A read-only plan skips configured project checks. A delivery run retains the usual writer reviews and configured checks. Resume uses the saved graph.

New runs automatically schedule ready work by task weight. Set `--max-parallel N` to change the ceiling or `--parallel N` for fixed concurrency. Both accept 1 to 100. Outside SOTA mode, standard quality allows four units of capacity, 18 tasks and 45 turns by default. Maximum quality allows eight units. Start only as many workers as useful and affordable. Verify provider capacity and available disk space. A direct batch needs at least one turn per task, an additional review per writer and one final decision. Allow extra turns for QA, questions, repairs and retries. Parallelism leaves task, turn and token limits unchanged. Token limits gate future starts using reported usage. Simultaneous active turns can exceed them.

Start with `team run "your objective"`. New runs select models from the Codex `model/list` catalog by default. Inspect the active configuration and routes with `team doctor`. Respect explicit project settings and pinned profiles. Check the reported model and effort in the run evidence before making claims about execution. Resume with the saved run ID and inspect its assignments before dispatch.

Give each writer distinct observable acceptance items. In maximum quality mode each item gets an ID such as `backend/orders#2`. Every ID needs a calibrated executable probe. Review the actual assertions and exact-commit receipts. A passing command can miss the behavior it claims to exercise. Coverage gaps can consume extra turns. Old plans naming just the writer can be upgraded automatically only if each target has one item.

Resuming an unchanged task retains its original skill list, even if the current matcher would choose differently. This preserves the identity of the frozen QA plan across upgrades. Confirm the saved assignments before resuming. Changes to the task contract require a new assessment of coverage.

Look for overlap warnings during planning. Assign one owner or an ordered dependency before execution where possible. If concurrent work conflicts, retain the controller’s reconciliation and review path. On a failed integrated check, repair the affected owners and verify fresh downstream results.

Poll the existing command session and `team status RUN --json`. Exit 20 means consolidated questions are pending. Keep the same run, ask the questions together, and use `team answer RUN --file ANSWER --non-interactive`. Queue context with `team steer RUN TEXT`. Resume interrupted work with `team resume RUN --non-interactive`.

If a maximum quality run stops during independent QA, check the named log and the status of the probe. For a completed failure, fix the product and verify the new commit. For a timeout, sandbox error or interruption, ordinary resumes share the original two launch attempts. A crash can consume an attempt. After repairing the environment, use `team resume RUN --retry-qa` on a failed or paused run to reopen unavailable checks. This action is recorded. Completed verdicts and the frozen plan stay in force. Never loop this option to seek a pass.

On completion inspect the delivery report and verification evidence. `team apply RUN` integrates a completed result into the user's checkout when requested. `--release` runs explicitly configured release commands after acceptance. A failed release needs inspection before a retry.
