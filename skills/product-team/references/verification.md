# Project verification

Discover the product's actual surface before selecting a check. Inspect the project's existing tests, scripts, run instructions and tools. Configure accepted command argument arrays in `.codex-team/team.toml` under `[run].checks`. These commands execute locally in a managed checkout, so use the project's approved development tooling and credentials policy.

Keep a project-specific feature map in `.codex-team/feature-map.md` or the project's established documentation location. Map user language to the source entry point, setup and launch commands, readiness signal, journey steps, expected outcome, failure/recovery path, and artifact location. For a web app include stable selectors and viewport expectations. For mobile include the actual simulator/device path. For a service include its API and observability endpoints. A CLI needs input/output and exit-code examples.

Prefer a reusable verification driver already in the repository. If it is missing and needed for the task, build the smallest project-native driver the project conventions permit. Prove one full journey before trusting the map. Capture screenshots, traces, logs or outputs when they establish acceptance. Inspect the artifacts, not just the exit code. Update the map when implementation changes its routes, controls, commands or outcomes.

Run independent checks against the sealed candidate and then the integrated result. A reviewer should reproduce substantive defects. An unavailable dependency, failed browser launch or timeout is a verification gap, not evidence of a product regression. For bug fixes demonstrate that the targeted check detects the old behavior. For concurrency or algorithmic invariants consider property checks, a deliberate mutant or a small formal model when that gives useful coverage. Respect project rules about persistent test files.

Use one independent reviewer by default. Add verification lanes with distinct failure hypotheses when risk warrants them. Extra agents should collect different evidence. After an edit, rerun the checks whose assumptions changed. Never transfer a pass from one commit to a different candidate.

Convert recurring demonstrated mistakes into small executable constraints or better APIs. Keep architectural rules scoped to the project that needs them. Avoid expanding AGENTS.md with repetitive incident narratives or copying another product's bans.
