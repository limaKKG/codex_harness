# Unattended Codex controller

Use `./.codex-team/bin/team run --non-interactive --file BRIEF` when the user wants the separate Codex app-server workflow. These threads appear in the harness dashboard and traces. They are not native children of the current host chat.

Select `--streams backend,ml` or a configured `--profile` to constrain staffing. Use `--quality max` for independent baseline-calibrated checks and bounded repairs. `--plan` is read-only planning or research. `--review-design` creates a design checkpoint.

For a known list in one stream, use `team run --batch batch.json --parallel 100 --max-tasks 100 --max-turns 120 --plan 'Review the listed modules'` for up to 100 independent reads. This starts model turns. Use a UTF-8 JSON object with `stream`, overall `acceptance` strings in an array, boolean `requires_regression` and a `tasks` array. Each task needs a unique lowercase slug `id`, a specialist `role` from `team roster`, `mode` of `read` or `write`, a `brief`, and arrays for `paths`, `depends_on` and `acceptance`. Use one owner per path or an explicit dependency. Omit `--plan` for writes. The saved batch replaces initial routing and lead planning. The director still evaluates delivery. A read-only plan skips configured project checks. A delivery run retains the usual writer reviews and configured checks. Resume uses the saved graph.

`--parallel` accepts 1–100 concurrent turns. Start only as many workers as useful and affordable. Verify provider capacity and available disk space. The standard defaults are four slots, 18 tasks and 45 turns. A direct batch needs at least one turn per task, an additional review per writer and one final decision. Allow extra turns for QA, questions, repairs and retries. Raising parallelism leaves budgets unchanged. Token limits gate future starts using reported usage. Simultaneous active turns can exceed them.

Give each writer distinct observable acceptance items. In maximum quality mode each item gets an ID such as `backend/orders#2`. Every ID needs a calibrated executable probe. Review the actual assertions and exact-commit receipts. A passing command can miss the behavior it claims to exercise. Coverage gaps can consume extra turns. Old plans naming just the writer can be upgraded automatically only if each target has one item.

Resuming an unchanged task retains its original skill list, even if the current matcher would choose differently. This preserves the identity of the frozen QA plan across upgrades. Confirm the saved assignments before resuming. Changes to the task contract require a new assessment of coverage.

Look for overlap warnings during planning. Assign one owner or an ordered dependency before execution where possible. If concurrent work conflicts, retain the controller’s reconciliation and review path. On a failed integrated check, repair the affected owners and verify fresh downstream results.

Poll the existing command session and `team status RUN --json`. Exit 20 means consolidated questions are pending. Keep the same run, ask the questions together, and use `team answer RUN --file ANSWER --non-interactive`. Queue context with `team steer RUN TEXT`. Resume interrupted work with `team resume RUN --non-interactive`.

On completion inspect the delivery report and verification evidence. `team apply RUN` integrates a completed result into the user's checkout when requested. `--release` runs explicitly configured release commands after acceptance. A failed release needs inspection before a retry.
