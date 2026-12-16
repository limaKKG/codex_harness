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

## Design the first screen around its job

Use this when the brief covers a landing page, onboarding entry, or a substantial redesign of the initial view. Write what the intended audience should understand and do from the first screen. For a landing page, decide whether a hero serves that job. Pair a concrete outcome with one visually primary action named for its result. Add a product image, example or substantiated claim when it resolves a real question about the offer. For a working app, let the current work, status or next action lead. Inventory each badge, supporting sentence and visual by the information it adds or the action it supports. Remove duplicates and filler.

Specify the reading order, dominant element, text widths, type roles, spacing and visual treatment. Use product or brand assets where appropriate and crop them for both narrow and wide layouts. Preserve the message and action when imagery fails to load or motion is reduced. Use effects to explain state or direct attention once the static composition works. Compare rendered screens with the same representative content. Check whether the heading, purpose and primary action are legible at the agreed starting viewport and reachable by keyboard, touch and scroll at narrow widths and enlarged text. Record the observed first action and result alongside the captures.

## Choose components for the stack

Use this when requirements call for a new component or system. Start with the project's packages, lockfile, component inventory and token ownership. Define the required semantics, states, interaction and theme variants. Prefer a local component that already covers them. Select one representative example with the riskiest behavior and check its actual dependencies, license, bundle or CSS impact, token overrides and rendered interaction before expanding adoption. Read registry source and proposed file changes before adding a component, and use the project's normal dependency workflow within task scope.

- In an existing React project using shadcn/ui, inspect its `components.json`, underlying primitives, aliases and tokens. Review the source added by the registry and compose it with local controls. A copied dialog, for example, still needs its focus return, dismissal and labels exercised in the app. [shadcn/ui documentation](https://ui.shadcn.com/docs)
- In a compatible React, Tailwind and Motion project, consider an Aceternity component for a specific effect that supports the content, such as a before-and-after product demo. Check the registry item's dependencies, touch and keyboard use, static presentation, reduced-motion behavior and cost on the target device. [Aceternity UI documentation](https://ui.aceternity.com/docs/cli)
- In a React project that needs a coherent theme and broad component coverage, evaluate Astryx where its stylesheet and token model fit. Try one representative form, table or app shell with project data. Check package maturity, CSS reset and theme integration, keyboard behavior and required variants before adopting it across surfaces. [Astryx architecture](https://astryx.atmeta.com/blog/how-astryx-works) · [Astryx components](https://astryx.atmeta.com/components/)
- On other web stacks, prefer local components or native HTML controls and adapt relevant patterns within the existing system. On native apps, use the project's platform components and verify the actual device interactions and accessibility tree.
