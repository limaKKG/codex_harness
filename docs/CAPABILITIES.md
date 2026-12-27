# Domain skills

Codex Team ships 21 portable skills across five shared workflows and sixteen domain additions. The same nine native roles perform the work. Skills supply decision methods, conditional tool recipes and acceptance evidence; they do not represent extra agents or installed engines.

## Use the library

Install or upgrade from this checkout, then start a fresh trusted project session so the host discovers the files:

```bash
./team -C /path/to/project install --host both --upgrade
cd /path/to/project
./.codex-team/bin/team capabilities
./.codex-team/bin/team capabilities quant-trading --json
```

The CLI lists the bundled inventory even outside a Git project. Detail JSON includes `name`, `description`, `path`, `files`, `roles` and `focus`. Canonical source paths describe the installed runtime's resources. For normal use, load the host's project skill from `.agents/skills/NAME` or `.claude/skills/NAME`; source checkout mirrors live in `skills/NAME`. Custom project skills remain available through the host even when they are not in the bundled catalog. The command lists guidance; it does not spawn agents or prove an optional tool is installed.

Ask naturally, for example:

> Use product-team to repair the checkout state and keyboard behavior. Select frontend-engineering and design-quality, keep the current stack, and have an independent reviewer exercise the actual flow.

> Use product-team for an NLP retrieval experiment. Have a scientist compare the current retrieval baseline before considering fine-tuning, and independently review the evaluation evidence.

> Use product-team to assess this HFT backtest using quant-trading. Check decision-time data, fees, fills, queue and latency assumptions. Produce a reproducible research decision.

An explicit skill uses the host's normal picker or invocation syntax. See [specialists](SPECIALISTS.md) for role and skill invocation. The coordinator attaches the selected skill paths and concrete acceptance to native worker handoffs, keeps the same task ledger and uses the existing review/repair loop. The planner suggests methods using English and Russian phrase rules. The coordinator checks the fit and resolves ambiguity.

## Automatic selection

Preview a brief with `./team capabilities --for "Close the June P&L" --json`. A native `work start` records brief-level `suggested_skills`. The planner first matches the native task title or the unattended task brief. It infers methods from keywords in the acceptance criteria only when that first pass finds no match. A single unmatched task can inherit the overall brief suggestions.

- Explicit `$skill-name` mentions in acceptance criteria also add methods when the title or task brief already matches. For example, “Fix React checkout” with “Use `$project-verification` instead of `$market-research`” selects `frontend-engineering` and `project-verification`. Free-text selection ignores unknown names and the coordinator invocation `$product-team`.
- The matcher separates common preferences, exclusions and follow-up requests. “Prefer `$research-lab` over `$market-research`” selects only the first method. “Вместо `$research-lab` возьми `$project-verification`” selects only the second. A list after “skip” stays excluded until a new instruction begins.
- Distinctive phrases can match directly. Weaker terms need a related action or topic within the same clause. The English and Russian rules suppress common exclusions and administrative requests, but can misread complex wording. For ambiguous requests, set an explicit list such as `"skills": ["market-research", "product-discovery"]` on a native task. This list overrides both keyword matches and free-text mentions. Use `"skills": []` to opt out. Duplicate or unknown names in the array fail validation.
- Inspect `board.<id>.skills`, `skill_source` and `skill_guidance`. Each guidance record gives the name, entrypoint path, resource root and `sha256` of the entrypoint's exact bytes at resolution time. Native resolution prefers the project's installed `SKILL.md` for the chosen host and falls back to the bundled entrypoint. The digest excludes references, scripts and other resources. A later native claim or submission flags a changed entrypoint with `changed_since_claim` and includes `claim_sha256` for comparison. Pass the current guidance to workers and reviewers.
- In the unattended controller the lead sees available methods and can include `$skill-name` in a task brief. Work and per-task review prompts receive bundled guidance. The unattended director receives read-only results at delivery. With `--quality max` the independent final audit also receives them. Its per-task review loop applies to writes. Explicit native plan arrays apply to the native workflow only.

The dashboard reports assigned methods. Validate the output against the task criteria, since assignment alone cannot establish that an agent read a reference or ran a tool. See [research and accounting examples](PRODUCT-RESEARCH.md).

## Check routing offline

Use `./team capabilities --evaluate docs/experiments/skills-instructions.json` to check mixed requests in English and Russian. To compare the combined development cases across Git revisions, [replay the routing example](IMPROVEMENT.md#replay-the-routing-example).

From a checkout or extracted archive, run the [English and Russian development cases](experiments/skills.json). An installed launcher can also read a case file by absolute path. The command needs no Git repository, model or network connection.

```bash
./team capabilities --evaluate docs/experiments/skills.json
./team capabilities --evaluate docs/experiments/skills.json --json
```

The report groups exact matches by workflow stage and by selection source. The 28 examples include 26 automatic assignments and two native overrides. A case matches when the selected and expected skill sets are equal, regardless of order. Misses and false positives count individual missing and unexpected skills. A case can contribute both. The JSON report includes each case's expected and selected names and a SHA-256 digest of the input file. A mismatch returns exit code 1 with a report. Invalid files return a nonzero exit code and a diagnostic on stderr.

See the [independently authored routing cases and known misses](VERIFICATION.md#bilingual-routing-pilot). To try a separate evaluation, save a UTF-8 JSON file in this format.

```json
{
  "split": "development",
  "cases": [
    {
      "id": "checkout-retry", "stage": "repair",
      "title": "Fix React checkout",
      "acceptance": ["Use $project-verification instead of $market-research."],
      "expected": ["frontend-engineering", "project-verification"]
    }
  ]
}
```

Use 1–1,000 cases in a file of at most 1,000,000 bytes. Each unique `id` and each `stage` starts with a lowercase ASCII letter and allows lowercase letters, digits, hyphens and underscores up to 40 characters. A stage labels the group only. Supply a nonempty `title` for the task title or task brief, an optional `acceptance` array of nonempty strings, and an `expected` array of distinct catalog names. Use `"expected": []` for a negative case. Optional `skills` follows the native override rules above, including `[]`.

This evaluates the shared task selector before any single-task inheritance from the overall brief. To estimate generalization, freeze a separate `"split": "held-out"` file before tuning, keep it outside the development set and record its digest. The split is the author's declaration. The bundled examples protect known behavior. To assess actual skill use and quality, run workers on unseen tasks and independently check the resulting artifacts.

## Coverage and default roles

| Skill | Specific method | Usual role |
| --- | --- | --- |
| product-team | Scope, ownership, native delegation, reviewed delivery | coordinator |
| project-verification | Real journeys, feature map and executable evidence | verifier |
| architecture-docs | Editable service boundaries and decision records | architect |
| research-lab | Bounded experiments, provenance and independent validation | scientist |
| design-quality | Content-led visual systems, accessible interaction and rendered review | designer |
| [design-md](../skills/design-md/SKILL.md) | Extract an existing design system and measure component roles across states | designer/builder |
| [stitch-ui](../skills/stitch-ui/SKILL.md) | Implement a supplied Stitch handoff and compare matched roles in the browser | builder/verifier |
| frontend-engineering | Browser state, async dependencies, composition and measured performance | builder |
| mobile-engineering | Native lifecycle, links, capabilities and device evidence | builder |
| backend-engineering | API/data invariants, transactions, retries and concurrent operations | builder |
| platform-engineering | Deployment identity, telemetry, recovery and operational measurement | builder/verifier |
| security-engineering | Threat/control reasoning, reachable failures and verified remediation | reviewer |
| nlp-engineering | Retrieval-stage diagnosis, adaptation data/loss and comparable evaluation | scientist/builder |
| computer-vision | Annotation geometry, source-group splits, error slices and device inference | scientist/builder |
| ml-systems | Training resources, data/run lineage and serving workload measurement | builder/scientist |
| market-research | Buyer counts, serviceability, obtainable volume and comparable offers | product/researcher |
| product-discovery | User fieldwork, opportunity evidence, investment memo and delivery brief | product/researcher |
| go-to-market | Positioning, buyer/channel fit, pricing, product-market fit and cohort experiments | product/researcher |
| financial-analysis | Unit economics, capacity forecasts, break-even price, cash and sensitivity | analyst/product |
| management-accounting | Reconciliation, actual P&L, shared cost allocation and ledger bridge | analyst/reviewer |
| quant-trading | Point-in-time causality, selection bias, costs and execution assumptions | scientist/analyst |

HFT is a detailed quant workflow, including order-book/fill/queue uncertainty and clock semantics. Generic low-latency measurement uses platform engineering when needed. Responsive web uses frontend engineering; native mobile is selected only when an OS/runtime boundary matters. Product, marketing or finance do not join an engineering task unless its outcome requires them.

See [web delivery and evidence](WEB-QUALITY.md) for web audit criteria, component compatibility, the Playwright workflow and a comparison with v0.7.0. Use the existing designer, builder and independent verifier for these tasks.

## Optional tools

Recipes explain fit, prerequisites, execution evidence and limitations. Reuse an existing project tool or connected host integration first. The core installer needs Python and Git; it does not install these tools, change model providers or enroll cloud services.

| Work | Evaluated optional sources/tools | Important boundary |
| --- | --- | --- |
| Interfaces | Playwright, axe-core, Storybook, WAI APG, DTCG | A rendered-state scan is not full accessibility or usability proof. |
| Native apps | Existing platform toolchain, Maestro | Simulator journeys and physical-device performance are different evidence. |
| APIs/data | Schemathesis, Testcontainers, PostgreSQL docs | Schema coverage and actual concurrent database behavior must be observed. |
| Operations | OpenTofu, Argo CD, OpenTelemetry, SRE methods | Config validation or sync does not establish a working/recoverable service. |
| Security | Scoped ASVS controls, Semgrep, Trail of Bits methods | Scanner findings need reachable-path analysis; a clean scan is limited evidence. |
| NLP | Hugging Face/TRL, lm-evaluation-harness, BEIR | Model/data licenses, leakage, evaluator configuration and full-run scope matter. |
| CV/ML systems | torchvision, FiftyOne/CVAT, vLLM, DVC, MLflow | Product edition, workload, hardware and fresh execution must be identified. |
| Finance/trading | SEC data, OpenBB, QuantLib, hftbacktest, NautilusTrader | Data rights and numerical conventions differ from valid trading evidence or authorization to trade. |

Source selection, repository metadata and rejected transfers are in [capability research](CAPABILITY-SOURCES.md). Tool recommendations are conditional, not a package dependency lock. Check the project's chosen release and current primary docs before adopting a recipe. Missing required runtime evidence remains unverified.

## Extend and evaluate

Add a bundled entrypoint at `codex_team/resources/NAME.SKILL.md` and optional files beneath `codex_team/resources/NAME/`; mirror them under `skills/NAME/` using `SKILL.md` as the entrypoint. Add optional role/focus guidance in `codex_team/resources/capabilities.toml`. Add free-text triggers in `codex_team/selection.py` when needed. A canonical name can already be selected explicitly. The installer and archive discover canonical skills and all nested resources automatically. Invalid names, required metadata and unsafe symlinks are rejected. Only the supported frontmatter string forms are parsed for discovery; this is not a general YAML processor.

For a project-only skill, use the host's normal project skill directory. The native installer preserves manually edited files and reports collisions. Inspect that report after upgrades; a preserved customized skill may require a deliberate merge of new guidance. Keep detailed tools and methods in conditional references so unrelated tasks do not load them.

A useful addition needs a distinct recurring decision method. Freeze realistic inputs and acceptance before comparing old and new guidance, use independent contexts, preserve outputs and report failures, cost/time and limits. Structural skill validation, a green controller suite and a pilot reasoning comparison measure different things. See [verification](VERIFICATION.md) for the executed checks and bounded results; the catalog is not proof of universal expertise or a guaranteed workflow speedup.
