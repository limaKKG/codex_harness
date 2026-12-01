---
name: mobile-engineering
description: Implement and debug native iOS or Android application behavior, platform integration, lifecycle, navigation and device performance, including React Native and Flutter native targets. Responsive web alone uses frontend-engineering.
---

# Mobile engineering

Use the existing builder, reviewer and verification remits with the same run ledger and owned paths. Preserve the project's native or cross-platform stack, signing configuration and manual settings. A mobile feature does not imply a framework migration, cloud build subscription, store submission or host tool reconfiguration.

## Identify the native boundary

Inspect the actual targets, installed framework/SDK versions, build variants and available devices. Determine whether native configuration is generated, managed by a framework or edited directly. Identify the application build and service configuration before changing runtime behavior.

Trace the affected action across application code and operating-system callbacks. Read [native runtime](references/native-runtime.md) for lifecycle, navigation/linking, permissions or device integration. Choose only the transitions relevant to the task: cold start, already-running entry, background/resume, interruption, denied capability or recovery. A browser-sized preview cannot establish these transitions.

Separate transient UI state from state that must survive a process restart or interrupted operation. Decide what the user should see when returning to the app and which external result is authoritative. Avoid duplicating an action when a callback or deep link is delivered again. Use the project's existing navigation, storage and request mechanisms before introducing new abstractions.

## Implement for each affected target

Keep shared behavior and platform-specific behavior explicit. Verify the framework and OS contract before changing manifests, entitlements, link handlers or native modules. Managed projects can require a different configuration path from projects exposing native code; do not edit generated output as though it were the source.

Use installed `design-quality` for layout, touch, safe-area, keyboard and accessibility acceptance. Native controls need their platform semantics and input behavior; web ARIA guidance is not a substitute. Use `architecture-docs` when app recovery, service contracts or data flows change.

Build the relevant application variant with the project's existing toolchain. Distinguish a compile/install failure from a runtime defect. Component checks can support diagnosis, but [React Native's testing guidance](https://reactnative.dev/docs/testing-overview) explains that JavaScript component tests do not exercise the underlying iOS or Android implementation.

## Verify the built application

Read [device verification](references/device-verification.md) when proving native journeys or making performance claims. Reuse the current device runner or host tools; optional Maestro applies only where its supported targets and local prerequisites fit. Record the binary/build, OS, physical device or simulator, backend and starting state for each result.

Run the critical affected journey and relevant interruption/recovery transitions. Assert the visible outcome and required persistence. State which targets and hardware capabilities were actually exercised. A simulator pass is useful functional evidence but does not establish physical-device performance or unsupported hardware behavior.

For performance work, choose an appropriate profile/release build and representative physical hardware, capture a baseline, identify the expensive subsystem and compare the same workload after the change. Keep functional, visual and performance evidence distinct.

Pass the exact candidate and artifacts through the existing independent review and repair workflow. Recheck affected behavior after fixes. Respect project restrictions on test files and use existing checks or temporary flows where needed. Missing required device evidence remains unverified; deliver the best verified result and the specific remaining check rather than relabeling another platform's pass.
