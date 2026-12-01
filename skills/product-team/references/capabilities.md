# Select domain skills for the task

A role owns a remit; a skill supplies the domain method. Keep the existing native team and choose skills from the task outcome. Read the host's available skill descriptions first and run `team capabilities` for the bundled inventory. `team capabilities NAME --json` exposes the recommended roles and resource files. The list describes bundled guidance, not installed external tools or additional running agents.

Load only the relevant entrypoints, then their conditional references. In an installed project use `.agents/skills/NAME/SKILL.md` for Codex or `.claude/skills/NAME/SKILL.md` for Claude; in a source checkout use `skills/NAME/SKILL.md`. Canonical entrypoints in `codex_team/resources` use a split storage layout; the CLI's `files` entries resolve their actual source locations. Respect a manually edited project skill when it differs from the bundled copy.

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
| Customer evidence, opportunities and product choices | product-discovery | product, researcher |
| Positioning, pricing, acquisition, sales and growth | go-to-market | product, researcher |
| Unit economics, cash, valuation and financial scenarios | financial-analysis | analyst, product |
| Trading research, point-in-time data and HFT execution | quant-trading | scientist, analyst |

Use `research-lab` when an experiment is needed, `architecture-docs` when service boundaries or their documentation change, and `project-verification` for executable user outcomes. These shared workflows remain the acceptance mechanism. A CSS correction does not require product discovery; responsive web alone does not require native mobile work; ordinary ML service plumbing does not require training or trading research.

Put selected skill names and absolute readable paths, input artifacts, the precise question, owned paths and domain acceptance into the host worker handoff. The ledger task title and acceptance should make this assignment visible. `team capabilities` does not spawn workers or attach prompts automatically. Use coordinator-supplied absolute launcher and skill paths when an isolated worktree does not contain the installation. Reviewers receive the same acceptance contract and exact candidate, then independently inspect evidence. Parallelize distinct ownership or verification hypotheses; a list of skills is not a request for one agent per skill.

Before adopting an optional tool, inspect the project's existing tools and available host connectors, then read the conditional recipe. Establish the missing capability, version/runtime/license fit, local setup, command or API, expected artifact and result interpretation. Preserve the project's toolchain unless replacing it is part of the task. Loading a skill neither installs a framework nor authorizes accounts, spending, publication or live trading. Continue useful work within existing authorization; obtain only genuinely missing decisions through the coordinator.

When a required tool, device, data source or runtime is absent, mark that evidence unavailable, preserve the best verified artifact and name the next executable check. Do not turn a source review into a claimed browser journey, training run or deployment. Reuse an existing external skill when it already provides the necessary tool integration. Add a new skill only for a recurring distinct method, and compare realistic outcomes against the existing guidance before claiming an improvement.
