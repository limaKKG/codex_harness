# Interface systems

Read this for a new visual direction, a reusable component family, or drift between design and implementation. Preserve the project's established language and content. A one-control repair does not require inventing a design system.

## Resolve the visual decision

Start with the actual task and representative content: real product names, long labels, prices, dense records or empty results, as relevant. Identify what the user must notice first and what action follows. Compare a small number of concrete layout treatments only where the brief leaves a consequential choice open. Explain the tradeoff using reading order, density, task completion and reference fit.

Make a compact working specification of type roles, spacing rhythm, content widths, color roles and feedback. Connect each decision to an existing token or component when possible. Check the same content at the narrowest relevant width and with expanded text before treating the layout as reusable. Motion should explain a transition; verify its reduced-motion behavior when used.

[Anthropic's frontend-design source](https://github.com/anthropics/skills/blob/main/skills/frontend-design/SKILL.md) is useful for grounding visual choices in the brief, planning before expansion and critiquing rendered results. Its aesthetic prescriptions are author guidance, not evidence that a style is universally better. The skill has an [Apache-2.0 license](https://github.com/anthropics/skills/blob/main/skills/frontend-design/LICENSE.txt); these instructions are an original synthesis.

## Trace tokens to components

For an affected component family, identify its semantic roles and required variants. Distinguish shared structure from behavior: a selected item, a focused item and a disabled item may need different representations. Trace a representative token from its source through theme resolution to the rendered component. Check that overrides preserve the intended relationship across relevant themes and states.

When interchange between tools is requested, inspect both the current export and the consuming tool's supported format. The [DTCG 2025.10 format](https://www.designtokens.org/TR/2025.10/format/) supplies typed values, groups and aliases. Validate references and types; preserve unknown vendor extensions rather than dropping them. Demonstrate the actual import/export path with a representative component before converting a whole library. Keep an existing token format when migration provides no requested benefit.

DTCG 2025.10 is a stable Community Group report, explicitly not a W3C Standard. Its format does not prove that a particular design tool supports every property or preserves a round trip. Reports and software have [different repository license notices](https://github.com/design-tokens/community-group/blob/main/LICENSE.md).

## Optional component catalog recipe

**Fit:** Use the existing component catalog or Storybook when a component family needs inspectable variants, themes and interaction states. An isolated page change may need only the application's current preview.

**Preconditions:** Inspect package scripts, lockfile, installed Storybook version and framework adapter. Use the project's configured launch command; do not run an installer to discover capabilities. Select the affected stories and control their data/context.

**Run:** Render each required state, then exercise the relevant action through the story's existing interaction mechanism. For Storybook, follow the installed version's [play-function workflow](https://storybook.js.org/docs/writing-tests/interaction-testing): query visible roles/labels, await actions and assertions, and reset shared state between stories. Check the component in the real application journey afterward.

**Evidence:** Retain the component/variant identity, data fixture, theme, viewport, inspected capture and observed interaction result. Show the correspondence between the reviewed specification and implementation.

**Limits:** A passing story does not verify navigation, backend persistence or every embedding context. Storybook is [MIT licensed](https://github.com/storybookjs/storybook/blob/next/LICENSE); hosted visual services are separate choices. Use existing checks or ephemeral exercises when project policy prohibits new persistent tests.
