# Project verification

Discover the product's actual surface before selecting a check. Inspect the project's existing tests, scripts, run instructions and tools. Configure accepted command argument arrays in `.codex-team/team.toml` under `[run].checks`. These commands execute locally in a managed checkout, so use the project's approved development tooling and credentials policy.

Keep a project-specific feature map in `.codex-team/feature-map.md` or the project's established documentation location. Map user language to the source entry point, setup and launch commands, readiness signal, journey steps, expected outcome, failure/recovery path, and artifact location. For a web app include stable selectors and viewport expectations. For mobile include the actual simulator/device path. For a service include its API and observability endpoints. A CLI needs input/output and exit-code examples.

Prefer a reusable verification driver already in the repository. If it is missing and needed for the task, build the smallest project-native driver the project conventions permit. Prove one full journey before trusting the map. Capture screenshots, traces, logs or outputs when they establish acceptance. Inspect the artifacts, not just the exit code. Update the map when implementation changes its routes, controls, commands or outcomes.

Run independent checks against the sealed candidate and then the integrated result. A reviewer should reproduce substantive defects. An unavailable dependency, failed browser launch or timeout is a verification gap, not evidence of a product regression. For bug fixes demonstrate that the targeted check detects the old behavior. For concurrency or algorithmic invariants consider property checks, a deliberate mutant or a small formal model when that gives useful coverage. Respect project rules about persistent test files.

Use one independent reviewer by default. Add verification lanes with distinct failure hypotheses when risk warrants them. Extra agents should collect different evidence. After an edit, rerun the checks whose assumptions changed. Never transfer a pass from one commit to a different candidate.

For the unattended controller, distinguish a completed assertion failure from missing execution evidence. Verify the commit, full check including criterion IDs, lane and phase. A repeated lookup of the same receipt supplies no new observation. When evaluating retry efficiency, count launches separately from requests. Test interruption and reopen the saved run. Check for false passes with malformed receipts and for false alarms with an independent correct implementation.

Convert recurring demonstrated mistakes into small executable constraints or better APIs. Keep architectural rules scoped to the project that needs them. Avoid expanding AGENTS.md with repetitive incident narratives or copying another product's bans.

## Compare revisions of a harness

When asked to improve a workflow, use traces from the current revision to identify a repeated failure. Freeze the editable paths, evaluator, tools, model settings and budget. Give a separate reviewer fresh cases for the final comparison. Keep their inputs, labels and scores out of development.

Use `team benchmark --spec EXTERNAL_DEV.json --baseline CURRENT_SHA --candidate PROPOSED_SHA --gate improvement --output ROUND.json` for deterministic development checks. A driver signals a verified failure by printing `CODEX_TEAM_REGRESSION` on its own line and exiting 1. Leave launch and setup failures unmarked. Confirm the input digest, command settings, commits and logs before relying on the result.

The gate requires a higher total, gains on at least two distinct cases and no losses or inconclusive executions. A repeated case counts once. The gate can pass with known failures. Review the diff and the remaining failures before using `improvement.next_incumbent` as the base for another round. Record rejected proposals too. The command leaves Git branches unchanged.

At the stop point, compare the initial and frozen final commits on the withheld cases once, without the development gate. Report gains and losses separately. Use fresh cases for a later search and keep required checks, independent review and the final audit in force.

For every release of Codex Team itself, follow `docs/RELEASE.md` in the source checkout. Freeze a separate coding evaluation, collect fresh paired worker receipts for the previous release and the exact candidate, and report checks, solves, elapsed time, token categories and any observed charges. Run `team release-check --baseline TAG --candidate HEAD --evidence /absolute/evidence.json --package` for the release archive. A passing comparison permits ties. Check the claimed benefits independently. Other projects keep their own release requirements.
