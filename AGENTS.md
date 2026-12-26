# Codex Team project guide

Codex Team is a local, portable workflow for native Codex, Claude Code and Antigravity teams. The active chat delegates through its host, and a durable local ledger preserves scoped tasks, evidence and a reviewed Git delivery branch. A separate app-server controller supports explicitly requested unattended jobs.

## Repository map

- `team` and `codex_team/cli.py` expose the CLI. `native.py` owns the native task ledger and `native_install.py` installs host-specific roles and skills. `capabilities.py` discovers canonical skill files and exposes the domain catalog. `selection.py` matches task descriptions to skills and resolves host or bundled guidance. Keep native and unattended handoffs aligned. `scheduler.py` applies fixed or task-weighted scheduling for native claims and unattended work. `batch.py` validates explicit controller assignments and their budgets. `handoffs.py` verifies declared Git artifacts. `metrics.py` replays native timing. See [parallel scheduling and evaluation](docs/ORCHESTRATION.md).
- `project.py` records project context and research packets. `guide.py` handles pinned root and scoped component instructions. `state.py` stores resumable state.
- `git.py` isolates and seals work. `verify.py` runs project journeys and preserves evidence. `evaluation.py` compares frozen commits with external cases. See [comparing harness changes](docs/IMPROVEMENT.md) for the optional development gate and independent final evaluation.
- `research.py` wraps the optional, pinned OpenResearch CLI and patched headless experiment engine. `architecture.py` and `resources/pele-render.mjs` maintain and render architecture documentation with Pele.
- `runner.py`, `codex.py`, `scheduler.py`, `quality.py`, `verification.py` and `probes.py` implement the unattended controller and map independent probes to writer acceptance items. `routing.py` selects [assignment tiers](docs/ADAPTIVE.md) by purpose, complexity and attempt. `catalog.py` resolves automatic routes and validates saved Codex choices. `antigravity.py` reads CLI model IDs. Keep exact session models separate from native subagent tiers. `settings.py` and `resources/defaults.toml` default new runs to automatic catalog routing and weighted scheduling. Preserve explicit project settings, host controls and saved runs. See [model selection](docs/SPECIALISTS.md#split-models-by-assignment).
- `codex_team/resources/` contains native roles, playbooks, the dashboard and canonical domain skills. Keep each `<name>.SKILL.md` and `<name>/` resource tree byte-identical to its installed-layout `skills/<name>/` mirror. `capabilities.toml` maps optional role/focus guidance; installation and archives discover skill resources automatically. `design-quality` supplies the UX/UI acceptance workflow. [Web quality](docs/WEB-QUALITY.md) connects component choice and React profiling to the optional Playwright helper in `project-verification/scripts/web-state.mjs`. Replace or adapt the driver to the actual project. The product-team consultation reference covers bounded evidence-based decisions. See [product research](docs/PRODUCT-RESEARCH.md) for the five business workflows, calculation tools and benchmark limits.
- `README.md` documents normal use. `docs/architecture/README.md` links the editable service model and rendered view. `docs/CAPABILITIES.md` documents domain selection and extension; `docs/CAPABILITY-SOURCES.md` records researched tool fit and provenance. `docs/INTEGRATIONS.md` covers optional engines; `docs/RESEARCH-2026-11.md` and `docs/VERIFICATION.md` record sources, evidence and known gaps.

## Development and verification

- Use Python 3.11 or newer and the standard library for the controller.
- Run `python3 -m unittest discover -s tests -v` from the repository root. Check the catalog with `./team capabilities --json`, routing with `./team capabilities --evaluate docs/experiments/skills.json`, native setup with `./team doctor --native` and project guidance with `./team guide --check`.
- Exercise CLI and installation changes in disposable Git repositories. `python3 tests/live_quality.py prepare` creates the existing live evaluation fixture.
- For selector changes, replay `docs/experiments/skills-instructions.json` alongside the original cases. Keep fresh final cases outside the revision loop.
- Build with `./team package --output dist/codex-team-VERSION.tar.gz` and verify installation from the extracted copy.
- After a service boundary or documented source changes, review `docs/architecture/architecture.json`, run `./team architecture render`, and verify `./team architecture check`. Optional engines are installed separately; their binaries, caches and experiment data stay in ignored local storage.

## Durable conventions

- Native agents run through the active host’s delegation tools. Record returned host IDs and exposed model data honestly, and resume the existing ledger across handoffs and context compaction.
- Keep root guidance concise and project-specific. Pin it at run start, apply component guides from the task base, and maintain source packets and feature maps when their facts change.
- Preserve the user’s checkout and manual settings. Isolate writers, enforce owned paths, and bind review, checks and audit to the exact submitted and delivered revisions.
- Use real product journeys and executable evidence for acceptance. Promote repeated demonstrated errors into scoped checks or APIs. Respect project restrictions on persistent tests, comments and artifacts.
- Use the native scientist for experimental reasoning and independent verification. OpenResearch supplies local execution and provenance; it must not start another coding-agent loop or silently change the user's model tools.
- Release commands and external actions follow the user’s authorization. Keep development artifacts and traces local unless sharing is authorized.
- Update this guide for durable structure or operating changes. Put individual run outcomes in the run state or verification record.
