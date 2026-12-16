# Verify one user journey in the browser

Choose a real, authorized environment, the current candidate and synthetic data. Use the existing runner for repeatable checks. For exploration use the host browser or an available [Playwright MCP](https://github.com/microsoft/playwright-mcp) session. A browser screenshot and a structural snapshot answer different questions. Review both appearance and behavior.

## Explore first

1. Record the build or commit, URL without secrets, fixture, browser version, viewport, motion preference and precondition. Confirm that the served build belongs to this task. Avoid using a shared user session or real payment, email or production mutations.
2. With MCP, inspect the available tools. Navigate, take a fresh accessibility snapshot and use current role/name references to fill fields, click and press keys. Refresh references after state changes. Take viewport screenshots of the actual result and inspect console and failed requests. Prefer an isolated temporary profile. When the project already provides a pinned server, launch its local executable with `--isolated` and an approved private output directory. Never register a global server or download a floating release automatically.
3. Exercise the primary action on narrow and wide layouts. Include keyboard entry, focus after opening and closing a dialog, and one likely failure and recovery. For forms try invalid input, correction, slow submission, a repeated action and success. Assert the visible outcome and, when promised, persistence after reload. For authentication use a designated test identity and check signed-out, authorized and expired states without storing tokens. Stop at a missing authorization boundary.
4. For a first screen, inspect the same composition with long content, slow media and reduced motion. Check that the primary action is readable, reachable and unobstructed. Use design-quality for visual decisions. Record which states were simulated, blocked or untested.

## Attach evidence to an existing Playwright journey

Use the optional [state helper](../scripts/web-state.mjs) with the project's Node Playwright page, ready state assertions and [axe integration](https://playwright.dev/docs/accessibility-testing). Pass the project's own `AxeBuilder` from `@axe-core/playwright`. Use a new context and `context.newPage()` so axe can open its analysis page. The helper loads no packages and opens no browser. Resolve the module from the assigned project-verification resource root. Use a private, fresh artifact directory per journey. `team verify` supplies `CODEX_TEAM_ARTIFACTS`.

Example inside an existing ESM driver, after navigating to a synthetic subscription form with a known validation message. Adjust the labels and outcome to the actual contract.

```js
import AxeBuilder from '@axe-core/playwright'
import { pathToFileURL } from 'node:url'
import { join } from 'node:path'

const { captureWebState } = await import(pathToFileURL(join(process.env.VERIFICATION_ROOT, 'scripts/web-state.mjs')))
await page.getByLabel('Email').fill('bad-address')
await page.getByRole('button', { name: 'Subscribe' }).click()
await page.getByText('Enter a valid email', { exact: true }).waitFor({ state: 'visible' })
await captureWebState(page, 'mobile-invalid', AxeBuilder)
```

Set `VERIFICATION_ROOT` to the absolute skill root in the driver environment, or resolve the assigned path directly. For a profile, include `mobile-invalid/report.json` and `mobile-invalid/viewport.png` in the journey's `evidence` array. Use unique lowercase slugs starting with a letter, up to 63 letters, digits or hyphens. Wait for the intended application state before each call. Let errors propagate, close contexts and browsers in `finally`, and keep artifacts private. Screenshots may reveal sensitive content. Use synthetic fixtures only. Do not send captures or page data to a registry.

The helper saves a viewport screenshot and a compact report without URL, element text, selectors or raw HTML. It throws for root overflow above one CSS pixel, serious or critical axe violations, or a URL change during capture. These are review triggers for ordinary responsive pages. Inspect intentional exceptions, such as a genuinely two-dimensional workspace, with explicit project criteria. A driver or scan error can leave partial evidence and must stay unverified.

When axe is unavailable and layout-only evidence is appropriate, pass `false` as the third argument. This records `not-run`. Never use it to bypass a required scan. Review incomplete and lower-impact axe findings, small target counts, running animations and offscreen focus manually. Geometry is a main-document heuristic. It misses clipped descendants, shadow trees, overlays and some custom controls. A target below 24 CSS pixels can have a [spacing or equivalent-control exception](https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html). A clean report cannot establish WCAG conformance, visual quality, interaction success or physical-device support. Link defects to the actual element and source location during review. Repeat the same actions after repair.
