# Native runtime

Read this for app lifecycle, navigation/linking, capability access or platform integration. Start from the installed framework and target SDK; cross-platform code still depends on operating-system behavior.

## Entry and interruption

Map the relevant entry points to one user outcome. A cold launch, a link delivered to an already-running app and a restored screen may enter through different callbacks. Record which state must already exist, which can load asynchronously and which action must run at most once for this flow.

[React Native Linking](https://reactnative.dev/docs/linking) distinguishes initial URLs from events delivered to a running app. Its native setup also distinguishes managed Expo configuration and projects exposing native code, with lifecycle-specific iOS forwarding. Inspect the project's actual configuration and installed version before changing it. Verify direct entry to the intended destination both before and after the app has run when linking is in scope.

For foreground/background work, identify which transitions suspend, resume, refresh or cancel the operation. [React Native AppState](https://reactnative.dev/docs/appstate) documents platform differences: an Android focus/blur event can occur without an AppState change, while iOS has an inactive transition. Do not reduce all interruptions to a single generic “background” event. Unsubscribe or clean up through the framework's established lifecycle mechanism.

## State and capability recovery

Trace where a partially completed operation is stored and how the app reconciles it with the service on return. A callback can arrive after the originating view is gone. Keep view lifetime separate from the operation's durable state when the feature requires recovery; verify that re-entry does not duplicate a submission or lose its result.

For a permission or external capability, inspect the target platform's current contract and existing project wrapper. Define visible behavior for granted, denied, restricted or unavailable access only as relevant to that capability. Repeated denial should offer a usable next action. A system dialog, notification drawer or external application can change focus without completing the original action.

Do not infer a device capability from a successful simulator UI flow. For example, the Linking documentation notes that a telephone URL cannot be handled by the iOS simulator's absent dialer. Record the actual target and substitute only the portion the fixture can represent.

## Reconcile shared and native configuration

Identify the source of each setting: framework configuration, checked-in native project or generated build output. Compare the shared API with its native registration and callbacks. Keep secrets and signing material out of diagnostics. Use the current project's build and configuration commands; do not regenerate or migrate native projects as an incidental repair.

When targets differ, explain the smallest platform-specific branch and its reason. Preserve common behavior above that boundary. Review manifests, entitlements and native-module changes alongside the user flow they enable; a code-level API call alone does not establish platform registration.

## Evidence to hand to verification

Describe the initial app/process state, external input or interruption, expected destination/result and required persisted state. The device-verification reference owns execution. For failures, retain the native/system log relevant to the action and distinguish configuration, build, driver and application defects.

React Native runtime and [documentation sources](https://github.com/facebook/react-native-website/blob/main/LICENSE) are MIT licensed. The linked APIs are concrete examples of native boundaries, not a recommendation to replace the user's framework. For Flutter, Swift or Kotlin implementations, resolve the equivalent contract in the installed framework/platform documentation before applying an API-specific change.
