# Device verification

Read this to prove a built native journey or investigate device performance. Use the project's existing test runner and platform tools first. Keep target/build evidence connected to the candidate in the normal verification workflow.

## Establish the target

Inspect configured build scripts, installed framework versions and available targets. Use only relevant version checks: `xcodebuild -version` for Xcode, `adb version` for Android tooling, or `flutter --version` for Flutter. These commands identify tools; they do not prove that a simulator boots, a device is authorized or an app builds.

Record the app identifier and build artifact, variant, OS version, physical device or simulator, backend and data state. Confirm the application installed on the selected target is the candidate being reviewed. Keep signing and credentials in the project's existing mechanisms.

## Optional local Maestro recipe

**Fit:** Repeatable UI journeys on supported Android devices/emulators or iOS simulators, particularly when a project has no suitable existing runner. It can exercise the compiled UI without adopting a new app framework.

**Preconditions:** Inspect the [Maestro repository](https://github.com/mobile-dev-inc/Maestro) and installed tool version. `java -version` checks its Java prerequisite; `maestro --version` and `maestro --help` identify the available CLI and commands. The inspected upstream README requires Java 17 or newer. A working target and installed application are separate prerequisites. Reuse an already-connected MCP interface if available; configuring one is a separate authorized tool change.

**Run:** Select the intended target with the installed version's documented mechanism. Reuse an existing flow or create a bounded temporary flow in run storage. Express user actions and visible assertions through the supported launch, tap, input and assertion commands, then invoke the installed CLI's documented local test command. Avoid hard-coded waits where the runner can wait for an observable condition. Capture a failed run before repairing either the product or a demonstrated driver defect.

**Evidence:** Keep the flow path or action sequence, app/build identity, target, tool version, exit/result output and inspected screenshots or recordings. Verify relevant persistence or recovery after re-entry; a successful tap is not the final business outcome.

**Limits:** The inspected README supports physical Android devices and iOS simulators, and explicitly excludes physical iOS devices. Confirm current support before planning coverage. Maestro's CLI is [Apache-2.0 licensed](https://github.com/mobile-dev-inc/Maestro/blob/main/LICENSE); Studio is a separately distributed non-open-source product and Cloud is a separate service. This recipe requires neither. Do not persist new test files where project guidance prohibits them.

## Optional native profiling recipe

**Fit:** A reproducible startup, scrolling, animation or resource-cost problem with an agreed metric.

**Preconditions:** Use the existing framework/platform profiler, a suitable profile/release build and representative physical hardware. Confirm the profiler's instrumentation overhead and the relevant OS/device configuration. A simulator can help diagnose logic but is not interchangeable with user hardware.

**Run:** Capture the baseline workload, locate the costly subsystem and change a bounded cause. Repeat with matching data, device and build settings. For Flutter native, the [official profiling guide](https://docs.flutter.dev/perf/ui-performance) recommends profile mode on physical hardware and distinguishes UI-thread work from raster cost. Investigate that distinction before changing widget structure or adding caches.

**Evidence:** Preserve the measured metric, environment, traces/profiles, workload and before/after comparison. Repeat when variance can reverse the conclusion. Describe any regression shifted to another interaction or resource.

**Limits:** Debug-mode checks and simulator hardware can distort timings. Flutter web needs browser performance tooling; native profiling instructions do not transfer automatically. Flutter documentation is [CC-BY-3.0 with separately licensed samples](https://github.com/flutter/website/blob/main/LICENSE). A profile supports its measured scenario, not a universal performance claim.
