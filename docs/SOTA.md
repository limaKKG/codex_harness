# SOTA mode for autonomous product teams

Give Codex Team one product outcome and the conditions that make it complete. The unattended Codex controller divides the application into areas, gives each area a product manager and keeps generating assignments until the integrated result passes review. It can start another round without a new message from you.

## Start a run

When running from a Codex Team checkout, use `./team -C /path/to/project` in place of `./.codex-team/bin/team`.

Use the installed launcher from the application repository. Start from a Git commit with a signed-in Codex CLI. Run `./.codex-team/bin/team doctor` to check model availability. The controller reads the committed product and uses separate Git worktrees. Your working copy stays on its current branch.

```bash
./.codex-team/bin/team run --sota --background \
  "Let customers edit a delivery address before dispatch. Include validation, accessible mobile and desktop forms, API persistence, order history and a useful recovery path when saving fails. Preserve existing checkout and verify the full journey."
```

For an application with ten distinct areas, let the director choose the areas and request ten managers. Provide the product goals in the brief, without a task list. Use the fixed limit below to admit up to 24 concurrent turns when the work and host allow it.

```bash
./.codex-team/bin/team run --sota --teams 10 --parallel 24 \
  --max-waves 8 --max-tasks 80 --max-turns 320 --max-tokens 4000000 \
  --quality max --background --file /absolute/path/to/product-brief.md
```

You can also ask the installed `$product-team` skill to use SOTA mode. It uses the Codex app-server controller. Its threads are visible through the harness status, dashboard and trace. The active chat’s native subagent limits and host settings stay unchanged. Claude Code and Antigravity can initiate a run when the Codex runtime is available.

The examples start real model calls. Starting small helps size a run for the machine and account. A manager can commission several specialist roles. They consume turns when a task actually calls for them. The service and local machine may impose lower limits.

## How work continues

1. **Set the goal.** The director inspects the product and records the outcome, acceptance criteria, assumptions and each area’s writable paths. With `--teams` it creates exactly 1–32 requested areas. Otherwise it chooses up to ten. Distinct outcomes such as account recovery and order tracking make good areas.
2. **Create the backlog.** Each manager examines the integrated product and its earlier results. It proposes features and verification work with a reason, specialist, scope and observable acceptance. P0 covers blockers, P1 core work and P2 finishing work. The scheduler takes higher-priority ready items first. Dependencies take precedence.
3. **Coordinate.** Managers and specialists have durable addresses such as `pm/orders` and `orders/edit-form`. They can send short messages with `team_send` and read `team_inbox`. The director sees all proposals and records shared interface decisions and cross-area dependencies. For example, an address form can wait for an API contract while a designer works on its error state. Dependencies also carry completed work and review evidence. Messages alone never grant write access or establish completion.
4. **Execute a wave.** The controller saves the whole graph before dispatch. Writers stay within their manager’s paths. Overlapping owners are ordered, and an independent reviewer inspects each proposed change before integration. Idle capacity fills as dependencies complete. An interrupted wave can resume from saved assignments, turn checkpoints and integrated commits.
5. **Find missing work.** After integration every manager reassesses the result. A new task has its own ID. Existing assignments are retained. Empty backlogs require evidence from all areas. An independent reviewer can return concrete gaps for another planning round.
6. **Accept the delivery.** Configured checks run on an isolated snapshot. With `--quality max`, independent lanes plan from the original baseline and the cumulative task contracts once the graph has closed. They calibrate executable probes and test the integrated commit. A separate final audit and the director review the candidate. Repairs go through scoped review and renewed verification. A failed gate leaves the run unfinished.

`--profile` and `--streams` constrain the specialist roster. The director and area managers still coordinate it. `--plan` limits the teams to read-only work. `--review-design` adds an explicit human checkpoint. SOTA supplies its own planning and coordination, so omit `--batch` and manual council settings.

## Monitor, pause and continue

`--background` starts a local process in a separate session and returns the run ID and log location. It continues while the machine and process run. It does not keep a machine awake or install a login service. A controller failure, stopped machine, provider limit, unresolved decision or exhausted budget can require intervention. The saved run survives terminal closure.

```bash
./.codex-team/bin/team status RUN --json
./.codex-team/bin/team steer RUN "Keep guest checkout unchanged."
./.codex-team/bin/team pause RUN
./.codex-team/bin/team resume RUN --background
```

Replace `RUN` with the printed ID. Inspect `mission.areas`, `mission.backlog`, `mission.open`, `mission.coordination`, `mission.goal_review_head` and `mission.audit_head`. An empty queue alone is insufficient. Verify `status=complete`, the accepted head and the delivery report. `steer` supplies context for subsequent turns. It does not rewrite completed work or the original ownership contract.

A pause takes effect at a controller boundary. Active work can finish. Wait for `paused` before resuming. The controller refuses a pause once release has been reserved. If the run is waiting for a decision, read `pending` and use `team answer RUN "your answer"`. To continue in the background, save the answer with `--queue` first, then resume. A non-interactive process returns exit 20 when waiting.

| SOTA default | What it bounds |
| --- | --- |
| 48 scheduling units | Automatic scheduling. An ordinary writer costs two units. Use `--max-parallel N` for weighted scheduling or `--parallel N` for a fixed cap between 1 and 100. |
| 8 waves | Rounds of actual assignments. An empty final assessment needs no execution wave. |
| 80 tasks | Cumulative assignments across all areas, including reads. |
| 320 turns | Model turns including planning, management, reviews and corrections. |
| 4,000,000 tokens | Reported total, including cached input. The limit is checked before a new turn. Turns already in progress can exceed it. |

Explicit command-line limits override project settings, which override the SOTA defaults. Other modes keep their existing limits. These ceilings are independent and do not guarantee that the largest possible backlog will fit. When the next wave exceeds a limit the pending work stays visible. To approve more capacity for that same run, use for example `team resume RUN --max-waves 10 --max-tasks 100 --background`. Inspect the error before changing budgets. A rejected or interrupted check needs its own diagnosis.

## Release authority

The default deliverable is a reviewed local Git branch and a report. Use `team apply RUN` when you want to fast-forward a clean checkout. For a real product, configure `run.checks` with commands that exercise the integrated application. Standard quality without checks relies on model evidence.

Use `--release` at start only with explicit authorization and reviewed `run.release` commands in `.codex-team/team.toml`. SOTA also requires configured checks or the maximum-quality path and executable evidence before release. The controller runs commands in order on the accepted snapshot after the audit and director pass. The environment identifies the delivery commit and branch. An interrupted external action can have taken effect. Inspect external state and receipts before any retry.

The [verification record](VERIFICATION.md#sota-product-teams) separates live Codex work from simulated parallelism. The [release procedure](RELEASE.md) applies when publishing Codex Team itself.
