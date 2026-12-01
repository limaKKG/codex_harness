# Accessible interactions

Read this when changing a control, form, dialog, navigation pattern or input behavior. Start with the actual surface and input methods; a browser accessibility tree and a native accessibility tree are different implementations.

## Specify the interaction contract

Prefer existing semantic controls and proven project components. For a custom web widget, read its relevant [W3C APG pattern](https://www.w3.org/WAI/ARIA/apg/patterns/) and define the accessible name, state, expected keys and focus transitions. [APG keyboard guidance](https://www.w3.org/WAI/ARIA/apg/practices/keyboard-interface/) explains why adding ARIA does not add keyboard behavior.

Trace entry, operation and exit. On dialog close, return focus to a sensible surviving target. When removing a focused item, keep focus visible and predictable. Distinguish selection from focus; making selection follow arrow-key focus can be disruptive if each movement triggers slow loading. Check actual tab and reading order rather than inferring them from visual placement.

For forms, verify that labels identify controls, validation explains a recoverable action and asynchronous feedback can be perceived. Inspect visible focus and contrast in the actual rendered state. Exercise affected native controls with their platform semantics and input behavior; do not translate web ARIA attributes into a native acceptance claim.

## Optional browser scan recipe

**Fit:** Use an existing browser automation integration with axe for automatically detectable web accessibility issues. It complements manual keyboard and assistive-technology assessment.

**Preconditions:** Identify the running candidate and browser. Inspect the project's installed Playwright and axe wrapper versions in its lockfile. Where the project exposes a local binary, `./node_modules/.bin/playwright --version` checks it without downloading a package. Otherwise use the existing package manager's local execution mechanism. Read that version's help and project scripts before choosing a run command.

**Run:** Drive the flow into the affected state, wait for the relevant UI to be present, then scan it. The [Playwright accessibility guide](https://playwright.dev/docs/accessibility-testing) documents scanning the current rendered state with `@axe-core/playwright`. Opening a menu or triggering a validation error must precede scanning that state. Reuse existing checks or a temporary exercise outside the repository when persistent tests are prohibited.

**Evidence:** Preserve the scan configuration, current state, violations and incomplete results, alongside keyboard actions and inspected captures. Explain narrowly scoped pre-existing exceptions; suppressing a subtree also suppresses checks of its children.

**Limits:** A zero-violation result does not establish WCAG conformance or usability. [axe-core](https://github.com/dequelabs/axe-core) explicitly identifies checks requiring manual review and does not support its color-contrast rule in JSDOM. Use a rendered browser for that evidence. Screen-reader behavior, understandable errors and full interaction sequences still need their own assessment; name unavailable checks.

Playwright is [Apache-2.0 licensed](https://github.com/microsoft/playwright/blob/main/LICENSE); axe-core uses [MPL-2.0](https://github.com/dequelabs/axe-core/blob/develop/LICENSE) with separately licensed dependencies. Neither requires adopting a hosted testing service for this local workflow. APG is published under the [W3C Software and Document License](https://github.com/w3c/aria-practices/blob/main/LICENSE.md).
