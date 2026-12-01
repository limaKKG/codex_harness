# React and Next.js performance

Read this only when the project uses React or Next.js and the task concerns a measured bottleneck, data fetching or reusable component composition. Inspect installed versions, rendering mode and project conventions first. Do not apply a React 19 API change to an older application.

## Diagnose before selecting a rule

Capture the slow interaction with representative data and the project's existing browser/framework profiler. Identify the observed cost: sequential requests, transferred JavaScript/data, hydration, repeated component work, layout/paint or service latency. Keep the workload and build mode fixed for comparison. A rule's priority label does not demonstrate that it is the bottleneck here.

The [Vercel performance skill](https://github.com/vercel-labs/agent-skills/blob/main/skills/react-best-practices/SKILL.md) provides conditional examples. Read the relevant rule rather than importing its whole catalog. Useful first questions are whether independent requests are accidentally sequential, whether a heavy feature is sent to users who do not use it, and whether server data crossing the client boundary is larger than needed.

For independent operations, [the async example](https://github.com/vercel-labs/agent-skills/blob/main/skills/react-best-practices/rules/async-parallel.md) illustrates concurrent execution. Confirm independence and failure semantics first; its numerical improvement claim is not a forecast for the current system. Defer or split a bundle only after checking loading behavior, dependency structure and the user's next interaction.

## Composition and rendering

Inspect state subscriptions and effect dependencies before adding memoization. Keep event-driven work with the event when the framework contract permits it, and avoid storing a second copy of state that can be derived reliably. Profile again to confirm that less work reaches the expensive path.

When reusable UI is tied to one state implementation, the [composition skill](https://github.com/vercel-labs/agent-skills/blob/main/skills/composition-patterns/SKILL.md) and [context-interface example](https://github.com/vercel-labs/agent-skills/blob/main/skills/composition-patterns/rules/state-context-interface.md) show how a provider can expose state and actions independently of presentation. Use that approach only when a real boundary benefits; a simple component may need no context. Keep provider scope and subscription cost visible.

## Optional profiling recipe

**Fit:** A reproducible slow user operation or explicit bundle/startup goal.

**Preconditions:** Inspect the installed React/Next versions in the lockfile and the project's build/profile commands. Confirm which build mode is suitable for the measurement and whether the available profiler changes runtime cost. Do not install a different framework or analyzer merely because a source uses it.

**Run:** Capture a baseline using the existing profiler or bundle analyzer, change one plausible cause, then repeat the same workload. Inspect both the metric and user behavior; moving work later can improve startup while delaying the next interaction.

**Evidence:** Save environment, data, build mode, repeated measurements when variability matters, and the trace/profile that connects the change to the result. Name tradeoffs and unmeasured paths.

**Limits:** Development-mode timings and upstream speedup claims are not production evidence. Both inspected Vercel skill entrypoints declare MIT, but no root license file was found during source research; link to and synthesize the methods rather than copying the upstream prompt corpus. These recipes do not require Vercel hosting.
