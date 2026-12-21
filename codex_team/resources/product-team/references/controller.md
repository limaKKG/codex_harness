# Unattended Codex controller

Use `./.codex-team/bin/team run --non-interactive --file BRIEF` when the user wants the separate Codex app-server workflow. These threads appear in the harness dashboard and traces. They are not native children of the current host chat.

Select `--streams backend,ml` or a configured `--profile` to constrain staffing. Use `--quality max` for independent baseline-calibrated checks and bounded repairs. `--plan` is read-only planning or research. `--review-design` creates a design checkpoint.

Give each writer distinct observable acceptance items. In maximum quality mode each item gets an ID such as `backend/orders#2`. Every ID needs a calibrated executable probe. Review the actual assertions and exact-commit receipts. A passing command can miss the behavior it claims to exercise. Coverage gaps can consume extra turns. Old plans naming just the writer can be upgraded automatically only if each target has one item.

Resuming an unchanged task retains its original skill list, even if the current matcher would choose differently. This preserves the identity of the frozen QA plan across upgrades. Confirm the saved assignments before resuming. Changes to the task contract require a new assessment of coverage.

Look for overlap warnings during planning. Assign one owner or an ordered dependency before execution where possible. If concurrent work conflicts, retain the controller’s reconciliation and review path. On a failed integrated check, repair the affected owners and verify fresh downstream results.

Poll the existing command session and `team status RUN --json`. Exit 20 means consolidated questions are pending. Keep the same run, ask the questions together, and use `team answer RUN --file ANSWER --non-interactive`. Queue context with `team steer RUN TEXT`. Resume interrupted work with `team resume RUN --non-interactive`.

On completion inspect the delivery report and verification evidence. `team apply RUN` integrates a completed result into the user's checkout when requested. `--release` runs explicitly configured release commands after acceptance. A failed release needs inspection before a retry.
