# Selecting and extending specialists

The native workflow installs nine reusable roles for research, architecture, implementation, review, verification, product, design, analysis and scientific experiments. Use a role to define a repeatable remit. Use the task packet to define its specific question, repository paths, inputs, dependencies and acceptance evidence.

## Request a specific specialist

In Codex, ask directly for the installed role. For example, “Use `team_designer` to inspect the mobile checkout flow, then have `team_builder` implement the accepted change and `team_verifier` exercise the result.” The coordinator selects the custom role when the host exposes that selector. A host with named delegation receives the corresponding role instructions in the child task. Inspect Codex CLI activity with `/subagents`. The documented custom-agent mechanism identifies a role by its `name` field. [Codex subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents)

Claude Code supports selecting an agent from the `@` picker, such as `@"team-designer (agent)"`, or typing `@agent-team-designer`. Natural-language requests can also name the specialist. `claude --agent team-designer` runs the main session with that definition. Use `claude agents --setting-sources project` to list project roles. [Claude subagents](https://code.claude.com/docs/en/sub-agents#invoke-subagents-explicitly)

A workflow skill has its own invocation mechanism. In Codex CLI and the IDE, use `$product-team` or `/skills`; in ChatGPT Work, select a skill through `@`. In Claude, use `/product-team`, `/project-verification`, `/architecture-docs`, `/research-lab` or `/design-quality`. Follow the current host's picker and available delegation tools. [Codex skills](https://learn.chatgpt.com/docs/build-skills), [Claude skills](https://code.claude.com/docs/en/skills)

These requests activate work through the native host. Role files and the ledger retain configuration and state. In this repository the source definitions live in `codex_team/resources/native_roles.toml`; `team install PROJECT` writes the host-specific files into the target project.

## Select the method separately from the role

Use `team capabilities` or `team capabilities NAME --json` for the bundled domain library. The [17-skill catalog](CAPABILITIES.md) maps methods to the same native roles. For example, a scientist can use `nlp-engineering` for retrieval/adaptation, `computer-vision` for annotation geometry and model evidence, or `quant-trading` for point-in-time trading research. A builder can use `backend-engineering`, `frontend-engineering`, `mobile-engineering`, `platform-engineering` or `ml-systems` without another agent definition.

The coordinator loads only applicable skills and conditional references, then includes their absolute paths, precise inputs and acceptance in the worker handoff. This also works when an isolated worktree does not contain the project's ignored installation files. The CLI exposes the catalog; the native host performs selection and spawning. Custom project skills remain discoverable through the host even when absent from the bundled catalog.

Use the [capability selection reference](../skills/product-team/references/capabilities.md) for narrow routing, tool fit and evidence limits. A task needing only an API change does not acquire product/growth work because those skills are installed. Optional tool recipes preserve the existing stack and actual authorization.

## Reuse a role before creating one

The existing `team_builder` can implement frontend, backend or infrastructure work with a scoped packet and the project's own conventions. `team_designer` can investigate interaction, accessibility, responsive layout and visual artifacts. A small frontend change can therefore use one builder and an independent reviewer. A design investigation can use the designer and verifier when their evidence is relevant.

Use the installed `design-quality` skill for a design brief, responsive and interaction states, baseline comparisons and independent inspection of the rendered interface. Invoke `$design-quality` in Codex CLI or `/design-quality` in Claude. It reuses the existing designer, builder and reviewer roles and connects their evidence to the normal verification and repair loop. Record the tested revision, viewports, journeys and before/after artifacts. Missing required visual evidence keeps that acceptance criterion unverified.

Divide implementation when file ownership, dependencies or independent acceptance criteria make the division useful. Shared tokens and interface contracts need a clear owner before parallel changes depend on them. Separate tasks can cover a distinct component, journey or verification hypothesis. Keep a tightly coupled component with one owner when splitting it would only add handoffs.

Create a custom role when the same specialist keeps needing a distinct instruction set, model choice or tool surface. A one-off request usually belongs in the task packet. The native task ledger accepts a role label and does not require every task to use the bundled catalog.

## Add a project role

Codex reads project roles from `.codex/agents/*.toml`. A standalone definition needs `name`, `description` and `developer_instructions`. Model and reasoning overrides are optional. Use the same name when asking the coordinator to select the role. Claude reads project Markdown definitions from `.claude/agents/` with YAML frontmatter and a role prompt. Its tool and model fields follow Claude's schema. The installer preserves custom files and reports collisions with managed definitions. [Codex custom agents](https://learn.chatgpt.com/docs/agent-configuration/subagents#custom-agents), [Claude agent files](https://code.claude.com/docs/en/sub-agents#write-subagent-files)

For a role the project uses in both hosts, maintain the corresponding TOML and Markdown files together. Choose a short, distinct role name with lowercase letters, digits, underscores or hyphens, starting with a letter. The native ledger supports labels up to 40 characters. Follow the host's naming rules for its file and `name` field. Keep the description short enough to help discovery, then put detailed behavior in the role instructions.

A role packet should identify:

- Its remit and the cases where it should be selected.
- Inputs it must inspect, plus its owned paths or analysis boundary.
- Required output and evidence, including the normal verification entry point.
- Model or tool restrictions needed for that work, and when it should escalate.

Keep project-specific domain knowledge in maintained project references and scoped guidance. Native role definitions provide the repeatable working method. Current installer model tiers can be configured under `[native.codex.TIER]` or `[native.claude.TIER]` in `.codex-team/team.toml`, followed by an upgrade of managed definitions. Inspect the installation report when a customized file is preserved.

## Research consultations

The coordinator can instantiate the same research role several times with different bounded questions. Use the [consultation workflow](../codex_team/resources/product-team/references/consultation.md) for independent proposals, evidence exchange, one challenge round and an explicit decision. Preserve the strongest dissent, uncertainty and next discriminating check. The workflow uses native agents and the existing run's notes and source packets.

Further specialist roles are justified by a recurring distinct remit. The consultation method, scoped task contract and real-surface verification can be improved without adding a persona for each activity.
