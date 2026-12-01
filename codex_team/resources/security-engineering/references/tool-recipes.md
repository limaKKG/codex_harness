# Security tool recipes

Use a tool to answer a defined control question. Inspect available project tooling and its version before adding a dependency. Keep scanner results subordinate to source and behavior evidence.

## Semgrep Community Edition

**Fit.** Use local structural rules to find a known pattern, narrow a review or identify variants of a demonstrated root cause. The [upstream README](https://github.com/semgrep/semgrep/blob/5a88dfb9531ba73375514bd8c3d1d2be4e0e6600/README.md) distinguishes Community Edition from commercial analysis capabilities.

**Prepare.** Identify target paths, languages, rules, generated/vendor exclusions and output location. Prefer the project's existing local rule set and inspect its provenance. Check the installed CLI's available scan and SARIF options. Selecting an engine does not grant permission to upload code, create an account or enable another service.

**Act.** Run the bounded local scan using explicit rules and retain raw findings, parse errors and skipped paths. For a custom pattern, use a known relevant case and a counterexample to check what the rule actually matches; keep such probes temporary when project rules prohibit saved tests. Follow each material match through reachable callers and existing controls.

**Evidence.** Preserve engine/rule versions, target revision, scan scope, exclusions, raw output and the reasoning that confirms or dismisses a candidate. If the scan is unexpectedly empty, inspect parsing, language support and selected rules before interpreting it.

**Limit.** The inspected README states that Community Edition analysis is bounded by a function or file. Zero findings cannot establish cross-file authorization, business logic or complete dataflow safety. The engine is LGPL-2.1; individual rules, proprietary engines and hosted capabilities have separate terms. No vendor performance percentage is an acceptance threshold.

## Differential review using source and history

**Fit.** Use for a security-relevant change with a meaningful baseline. The inspected [Trail of Bits skill](https://github.com/trailofbits/skills/blob/149d7b21f4067765b82e67029730b42d228ef4b4/plugins/differential-review/skills/differential-review/SKILL.md) supplies useful ideas about risk, history, callers and attacker scenarios.

**Prepare and act.** Inspect the exact diff and relevant baseline behavior. Prioritize changed enforcement, input validation, sensitive state transitions and external calls according to reachable impact. Read the purpose of removed controls in their history, then follow affected callers until the important assumptions are clear. A caller count can guide attention but cannot determine severity by itself.

**Evidence.** Record what changed, who can reach it, which earlier invariant matters and a concrete failure or attack path. Bound the depth of review according to the task and available evidence. Use the project's current report or run record.

**Limit.** The source is [CC-BY-SA-4.0](https://github.com/trailofbits/skills/blob/149d7b21f4067765b82e67029730b42d228ef4b4/LICENSE). This recipe is original synthesis with attribution, not an installed marketplace or copied skill. Do not inherit its host-specific nested agents, file-count thresholds, mandatory report format or estimated review times.

## Existing dependency, secret and runtime checks

Use a project's established scanner when its supported ecosystem and output answer the question. Record the lockfile or artifact identity and distinguish a dependency match from demonstrated reachable impact. A secret-like string needs contextual triage; do not print the value or validate it against an external service without authorization for that action.

For API-bound controls, existing integration checks or a temporary HTTP probe may provide stronger evidence than another static scan. `backend-engineering` covers optional schema-driven checks; authentication setup and coverage must be verified before trusting their results. Keep account creation, paid services and new infrastructure outside an ordinary local review unless the user requested them.
