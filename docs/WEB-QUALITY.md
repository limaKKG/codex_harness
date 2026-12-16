# Web UI delivery

Start a fresh trusted project session after upgrading. Invoke `$product-team` in Codex or `/product-team` in Claude Code. Give the team a real user action and the constraints that matter.

> Build a Next.js landing page for the existing invoicing product. Use a sample invoice to show what the product does. Reuse the current component system. Check the signup form in a browser at narrow and desktop sizes. Compare startup JavaScript and time to the first successful interaction with the current build.

Preview the methods before dispatch.

```bash
./.codex-team/bin/team capabilities --for "Build a Next.js landing page and test it in the browser" --json
```

This example selects design-quality, frontend-engineering and project-verification. Give the designer and builder the same content, states, brand constraints and performance goals. Hand the independent verifier the acceptance criteria and an isolated build of the exact candidate. Keep missing evidence visible. Return a demonstrated defect to the same task owner and check the repaired revision again.

Selection uses English and Russian phrase rules. Split product decisions from implementation. For example, “Build a landing page and validate demand” can select discovery alone. Give each task a clear title or supply an explicit native [skills array](CAPABILITIES.md#automatic-selection). An assignment does not establish that a check ran.

## Decisions on the proposed tools

| Source | What the harness uses | When to skip it |
| --- | --- | --- |
| [Vercel Web Design Guidelines](https://github.com/vercel-labs/agent-skills/tree/main/skills/web-design-guidelines) | A local [web review matrix](../skills/design-quality/references/web-interface-review.md) links source inspection to rendered checks, repairs and severity. | Distinguish editorial taste from accessibility requirements. No rule-count guarantee or live prompt download. |
| [Vercel React Best Practices](https://github.com/vercel-labs/agent-skills/tree/main/skills/react-best-practices) | [Trace-based diagnostics](../skills/frontend-engineering/references/react-performance.md) prioritize dependent requests, client payload, hydration, expensive renders and motion. | Skip framework-specific advice on other stacks. Measure the first interaction after deferring work. |
| [shadcn/ui](https://ui.shadcn.com/docs/cli) | Reuse existing primitives. Check aliases, theme and [components.json when present](https://ui.shadcn.com/docs/components-json). Preview registry changes with the installed CLI's supported dry-run or diff options. | Preserve local modifications. Avoid introducing a second control system to style one modal. |
| [Aceternity UI](https://ui.aceternity.com/) | A separate registry for selected React effects. Prototype one effect that clarifies the product, then compare the static and reduced-motion versions. | Drop effects that delay the primary action, obscure content, require incompatible dependencies or lack suitable usage rights. |
| [Astryx](https://astryx.atmeta.com/) | Evaluate for a broader React 19+ system. Its [beta architecture](https://astryx.atmeta.com/blog/how-astryx-works) supports precompiled styling as well as a StyleX source path. | Adding a second theme and reset for a single hero has little benefit. |
| [Playwright MCP](https://github.com/microsoft/playwright-mcp) | Interactive browser exploration via the host when available. Use a real driver and [state evidence](../skills/project-verification/references/browser-journey.md) to repeat the journey. | Skip global setup. An accessibility snapshot alone cannot establish visual quality, actual completion or accessibility conformance. |

These are original conditional methods in the existing skills. Installation copies their guidance and an optional Node module. It adds no UI packages, runtime dependencies, global configuration or MCP servers. Review registry code, license and dependency changes within the target project's rules. The controller remains standard-library Python.

## Acceptance example

For a form, establish a synthetic account or local fixture, exercise validation and correction, check a pending state and verify success. Repeat with keyboard and touch where applicable. Capture the precise state after a visible assertion. In addition to document overflow, check that each required action and field fits its container, including open disclosures and sticky regions. Deliberate internal scrolling needs keyboard access and a visible route to every control. The [browser guide](../skills/project-verification/references/browser-journey.md) shows the module call and evidence names. Use `team verify` for receipts. Inspect actual captures and separately evaluate design, functionality, accessibility and performance.

## Development evidence, 16 December 2026

- **Routing.** On 39 hand-authored English and Russian prompts, exact matches across the three web methods went from 14 on v0.7.0 to 39 after refinement. Fourteen follow-up scope checks and the previous 36 business checks passed. These prompts informed implementation. No held-out accuracy or design-quality improvement is inferred.
- **Interaction.** A disposable Microsoft Playwright MCP 0.0.87 session used isolated Chrome to open a local form, enter invalid data, read the error, correct the input and observe success. No external subscription was created. A separate installed Playwright 1.66.0 and axe 4.14.1 journey exercised touch and keyboard validation, pending submission and recovery. Injected overflow, an unnamed button and navigation during capture triggered failures.
- **Real dashboard.** At 360 × 640 the old assignment table required horizontal scrolling despite zero document overflow. A container-width assertion reproduced that failure. A first revision triggered an axe finding for keyboard access to a scroll region. The repaired dashboard uses labelled values at narrow widths and focusable scroll regions. The driver opened and closed the workspace, filtered the timeline, checked an empty result and restored it. Entry, assignment and filtered states at 360 × 640 and 1280 × 800 produced six screenshot/report pairs. Narrow mode used touch emulation and reduced motion.
- **Limits.** Chrome emulation covers the exercised layouts. Physical devices, production authentication, real payment paths and visual approval for another product remain unverified. No React production application was profiled and no speedup is claimed.
