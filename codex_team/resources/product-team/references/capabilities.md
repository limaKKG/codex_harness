# Select domain skills for the task

A role owns a remit; a skill supplies the domain method. Keep the existing native team and choose skills from the task outcome. Read the host's available skill descriptions first and run `team capabilities` for the bundled inventory. `team capabilities NAME --json` exposes the recommended roles and resource files. The list describes bundled guidance, not installed external tools or additional running agents.

Load only the relevant entrypoints, then their conditional references. In an installed project use `.agents/skills/NAME/SKILL.md` for Codex or `.claude/skills/NAME/SKILL.md` for Claude; in a source checkout use `skills/NAME/SKILL.md`. Canonical entrypoints in `codex_team/resources` use a split storage layout; the CLI's `files` entries resolve their actual source locations. Respect a manually edited project skill when it differs from the bundled copy.

Check each stage against its observable outcome. For example, a backend task that must enforce access rights can name `$security-engineering` in its acceptance criteria. The selector adds explicitly requested methods alongside title matches. It infers methods from other acceptance keywords only when the title has no matches. Use the native `skills` array for a deliberate override. A selected skill does not require a separate worker.

For a proposed routing change, use `team capabilities --evaluate /absolute/path/to/cases.json --json`. Freeze realistic titles, acceptance items, stage names and expected skill sets first. Review both missing and unexpected methods, including unrelated requests. A mismatch returns exit code 1 with a report. Separately verify what the assigned worker produced.

| Task decision | Skills to consider | Default native remit |
| --- | --- | --- |
| Interface hierarchy, layout, interaction and visual acceptance | design-quality | designer, reviewer |
| Browser behavior, components and frontend performance | frontend-engineering | builder, verifier |
| iOS/Android lifecycle, app links and native device behavior | mobile-engineering | builder, verifier |
| API, database, retries, migrations or concurrency | backend-engineering | builder, architect |
| CI/CD, deployment, recovery, telemetry or service latency | platform-engineering | builder, verifier |
| Threat/control review or a material security-boundary change | security-engineering | reviewer, builder |
| Retrieval, language-model adaptation or evaluation | nlp-engineering | scientist, builder |
| Image/video data, annotations, geometry and model errors | computer-vision | scientist, builder |
| Training resources, experiment lineage or inference serving | ml-systems | builder, scientist |
| Market size, reachable buyers, direct and indirect competition | market-research | researcher, product |
| Customer interviews, user needs, feature validation and investment decisions | product-discovery | product, researcher |
| Ledger, settlement reconciliation, actual product P&L and close | management-accounting | analyst, reviewer |
| Positioning, pricing, acquisition, sales, product-market fit and growth | go-to-market | product, researcher |
| Unit economics, capacity, break-even, cash, valuation and forecasts | financial-analysis | analyst, product |
| Trading research, point-in-time data and HFT execution | quant-trading | scientist, analyst |

For a web build, pair design-quality with frontend-engineering where layout or interaction decisions matter. Give project-verification to the verifier for the final browser journey. Use the existing project driver, an available isolated Playwright MCP session for exploration, or the optional Playwright state helper for repeatable evidence. Check desktop and narrow layouts, relevant keyboard and touch flows and recovery from failure. Require an independent inspection of the resulting captures. Keep visual preferences, accessibility failures and measured performance separate. Pure component profiling needs no redesign. A library name alone never authorizes project or global installation.

For a funding decision compare the current workflow with feasible alternatives. Pass the same buyer, period, evidence and constraints from market and user research into the financial model. Ask the reviewer to check the binding constraint and strongest reason to decline. Preserve uncertainty and name the next test or delivery acceptance. Use [consultation](consultation.md) if competing options merit independent challenge. A bookkeeping request alone needs no strategy work.

Use `research-lab` when an experiment is needed, `architecture-docs` when service boundaries or their documentation change, and `project-verification` for executable user outcomes. These shared workflows remain the acceptance mechanism. A CSS correction does not require product discovery; responsive web alone does not require native mobile work; ordinary ML service plumbing does not require training or trading research.

Check `work plan` selections against this table. A task-level `skills` list replaces automatic matching. Put selected skill names and absolute readable paths, input artifacts, the precise question, owned paths and domain acceptance into the host worker handoff. The ledger task title and acceptance should make this assignment visible. `team capabilities` does not spawn workers or attach prompts automatically. Use coordinator-supplied absolute launcher and skill paths when an isolated worktree does not contain the installation. Reviewers receive the same acceptance contract and exact candidate, then independently inspect evidence. Parallelize distinct ownership or verification hypotheses; a list of skills is not a request for one agent per skill.

Before adopting an optional tool, inspect the project's existing tools and available host connectors, then read the conditional recipe. Establish the missing capability, version/runtime/license fit, local setup, command or API, expected artifact and result interpretation. Preserve the project's toolchain unless replacing it is part of the task. Loading a skill neither installs a framework nor authorizes accounts, spending, publication or live trading. Continue useful work within existing authorization; obtain only genuinely missing decisions through the coordinator.

When a required tool, device, data source or runtime is absent, mark that evidence unavailable, preserve the best verified artifact and name the next executable check. Do not turn a source review into a claimed browser journey, training run or deployment. Reuse an existing external skill when it already provides the necessary tool integration. Add a new skill only for a recurring distinct method, and compare realistic outcomes against the existing guidance before claiming an improvement.
