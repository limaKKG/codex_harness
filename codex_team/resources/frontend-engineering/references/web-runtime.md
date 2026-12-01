# Web runtime

Use this for browser state transitions, navigation, asynchronous behavior and application-level evidence. Select the sections relevant to the requested change.

## State and asynchronous ownership

Follow an action from input to request to rendered result. Identify the owner of each value and the point at which it becomes authoritative. A server-confirmed save, optimistic local display and cached record are separate states. Decide what reload, back/forward navigation and a direct URL should restore. Keep transient controls local unless the feature needs sharing or persistence.

Inspect the request dependency graph. Start independent work together; keep dependent operations ordered. Define what happens when inputs change during a request or a user repeats an action. Use the project's cancellation, request identity or cache mechanisms to prevent an older result from replacing newer state. For optimistic changes, define rollback or reconciliation and make failures recoverable. These are choices driven by the flow, not a requirement to add a state library.

At server/client boundaries, check ownership of authentication, cache scope and serialization. Avoid transferring unused data to the client or sharing mutable user-specific state across server requests. Check actual framework behavior before touching hydration or lifecycle code. A render effect that repairs contradictory state can conceal an ownership problem.

## Component contracts

Separate the values a component displays from actions it requests and platform behavior it owns. Reuse an existing controlled/uncontrolled convention. Put shared state at the narrowest owner that actually needs it; unrelated screens should not acquire a new global dependency.

For complex reusable components, explicit variants or composed subcomponents can express valid arrangements more clearly than many interacting boolean flags. The [Vercel composition source](https://github.com/vercel-labs/agent-skills/blob/main/skills/composition-patterns/SKILL.md) illustrates this in React. Treat its provider design as a conditional example, not a required pattern in other frameworks.

## Optional real-browser recipe

**Fit:** Use existing application automation or Playwright for repeatable navigation, form, persistence and recovery journeys. Reuse a component catalog for isolated states, then verify the integration in the actual application.

**Preconditions:** Inspect package scripts, lockfile, runtime version and the existing runner configuration. `node --version` identifies Node; `./node_modules/.bin/playwright --version` identifies a locally exposed Playwright binary. Use an equivalent local package-manager command where needed. Check installed help and configured scripts for the supported browser, tracing and target-selection options; avoid download-on-execution defaults.

**Run:** Start the authorized application configuration and identify its URL/backend. Drive the smallest journey that crosses the changed boundary using visible text, roles and labels where available. Assert the resulting user state and relevant server persistence. Exercise direct entry, reload or history only where promised by the feature. Retain the failure trace before repair and run the affected path again afterward.

**Evidence:** Record candidate revision, URL/service, browser/version, content fixture, action sequence, result and trace/capture paths. For a mocked dependency, identify the replacement and do not claim the real integration passed.

**Limits:** A passing browser journey covers the exercised environment and states. It does not prove native app behavior, all browsers or complete accessibility. For accessible interaction, use the installed design-quality reference and the [Playwright accessibility guide](https://playwright.dev/docs/accessibility-testing); scans must occur after entering the relevant state. Respect restrictions on new test files and keep temporary exercises in run storage.
