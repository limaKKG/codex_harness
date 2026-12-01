# Backend tool recipes

Select a tool only when it answers a gap in the requested change. Inspect the project's installed version and commands first. Optional packages, containers and credentials are preconditions to resolve within the task's existing scope.

## Schemathesis for API contracts and operation chains

**Fit.** Use when the service exposes a useful OpenAPI or GraphQL contract and generated requests can explore behavior beyond existing cases. The inspected [upstream README](https://github.com/schemathesis/schemathesis/blob/9357aa23de8e4b87e03f5cc79d85bad60a717d58/README.md) describes schema-driven inputs, linked operations and reproducible reports.

**Prepare.** Identify a disposable or authorized development target and prove which service instance it is. Determine the operation scope, credentials, data fixture, request budget and cleanup. The tool sends real requests that can create, modify and delete data. Do not aim a general schema run at production by default.

**Act.** Use the project's available CLI or Python integration. The basic CLI entry point is `schemathesis run SCHEMA_URL`; inspect its version-specific options to bound operations, rate and generated examples. Configure authentication without placing secrets in reports. When a producer and consumer are not linked, inspect the response schema and relevant status code before adding a justified OpenAPI link. Read the [stateful guide](https://github.com/schemathesis/schemathesis/blob/9357aa23de8e4b87e03f5cc79d85bad60a717d58/docs/guides/stateful-testing.md) only if operation chains or setup hooks are needed.

**Evidence.** Preserve schema identity, target revision, selected operations, exercised links, failure sequence and minimized reproduction. Inspect why operations were skipped. Zero covered links can mean no producer succeeded, credentials failed, or filters removed a required operation.

**Limit.** Schema coverage measures the described contract, not every business invariant. Confirm relevant domain rules against persisted state. Schemathesis is MIT-licensed; consult the selected version before reusing implementation code.

## Testcontainers for a real disposable dependency

**Fit.** Use when database-specific SQL, constraints, migrations or dependency behavior cannot be established by the current fixture. Prefer an existing container fixture or the project's own language binding. The inspected [Python repository](https://github.com/testcontainers/testcontainers-python/tree/346caf04f36f983ad91fe2d12ae3b0f4e88c5caf) demonstrates the method; it does not prescribe Python for every backend.

**Prepare.** Confirm a working Docker-compatible environment, a compatible driver and an image version matching the intended dependency. Understand socket access, the resource reaper and cleanup in that environment. Keep the fixture isolated from the user's database.

**Act.** Start the dependency through the project's supported fixture, use its returned address and credentials, and apply the actual migrations. Assert the server/version or another instance marker before exercising the changed behavior. For transaction races, create independent sessions with real commits. Capture failure details before teardown.

**Evidence.** Record image identity, effective database version, schema state, executed migration path, connection identity and resulting data. Verify cleanup without removing unrelated containers or volumes.

**Limit.** A container reproduces the selected service version, not every production setting, storage system, replica or network failure. No container runtime should be installed merely to make a task look more thorough. Testcontainers Python is Apache-2.0-licensed; other language bindings and images have their own terms.

## Existing tools remain the default

An existing SQL client, service CLI, HTTP client or verification driver can supply better evidence with less setup. Use temporary scripts only when they make a specific state transition or competing schedule observable. Retain the command and relevant outputs in the run's evidence; obey the project's restrictions on saved tests and artifacts.
