# React and Next.js performance

Read this only when the project uses React or Next.js and the task concerns performance, data fetching or reusable component composition. Inspect installed versions, router, rendering mode, build tooling and project conventions first. Use APIs supported by the installed version.

## Diagnose before selecting a rule

Pick a route, representative data and a measurable outcome such as the first screen's Largest Contentful Paint (LCP), time until the main control responds, or input-to-paint latency for a filter. Capture a baseline using the project's production build where available. Record a cold direct visit and a representative warm path when both matter. Use the same viewport, device or CPU setting, network, browser, fixture and cache conditions for before and after runs. A profiler can add overhead, so use matching profiling configurations for diagnosis and confirm the user-facing result in the regular build. [React Performance tracks](https://react.dev/reference/dev-tools/react-performance-tracks) · [LCP breakdown](https://web.dev/articles/optimize-lcp) · [Interaction latency](https://web.dev/articles/optimize-inp)

| Trace signal | Inspect first | Candidate change to test |
| --- | --- | --- |
| A needed request starts only after another finishes | Network initiators, server timings and true data or authorization dependencies | Start independent work together or remove a redundant request |
| Main content appears late | Document response, resource discovery and transfer, then element render delay | Improve the measured phase, such as discovering the hero image in initial HTML |
| Content appears but a control responds late | Initial route chunks, JavaScript evaluation, hydration and long tasks | Narrow the client boundary or defer an interaction-only feature |
| Interaction spends most of its time in React commits | React profiler, subscriptions, unstable props and effects | Localize updates or memoize the expensive work with stable inputs |
| Animation drops frames even with few React commits | Layout, paint, raster and compositing in a browser trace | Simplify the effect, reduce its affected area or choose compositor-friendly properties |

Vercel's React guide prioritizes waterfalls and startup bundles before server and client data paths, rendering and lower-level work. Use that order to look for expensive causes when the symptoms fit, then follow the trace. Select individual rules with matching preconditions. Upstream benchmark figures describe their workloads. [Vercel React Best Practices](https://github.com/vercel-labs/agent-skills/blob/main/skills/react-best-practices/SKILL.md)

## Request and rendering paths

For independent required reads, such as a product record and shipping regions available to the same authorized request, initiate both as soon as their inputs are ready and await them together. Use `Promise.all` when the route needs both outcomes and a rejection should fail that operation. Keep a request for account-specific offers behind the authorization and account lookup it depends on. For optional reviews, use a separate loading and error boundary where the stack supports streaming and the product screen remains useful on its own. Preserve retries, cancellation and ordering. [Vercel concurrency rule](https://github.com/vercel-labs/agent-skills/blob/main/skills/react-best-practices/rules/async-parallel.md) · [Next.js data fetching](https://nextjs.org/docs/app/getting-started/fetching-data)

Inspect duplicate fetch initiators across the server, hydration, shared client cache and navigation. If initial data and an immediate client fetch satisfy the same freshness requirement, use the project's supported mechanism to seed or reuse the data. Preserve intentional revalidation and verify when data changes. Check whether reuse is per request or shared across requests, which inputs identify the cache entry, and how mutations invalidate it. Test across identities when a result depends on the viewer. Use the installed framework's caching semantics for its router and version. [Next.js data fetching](https://nextjs.org/docs/app/getting-started/fetching-data)

## Startup JavaScript and hydration

In the Next.js App Router, inspect the import path from each `'use client'` boundary and the serialized data crossing it. For example, render an article and its header on the server, and keep the interactive share or save control in a small Client Component. Pass the fields that control needs. Preserve existing server-rendering or client-rendering architecture on other stacks. Use the existing analyzer for the project's bundler and compare the affected route's initial transfer and JavaScript execution alongside chunk size. An import rewrite earns its place when the actual module graph or evaluation cost changes. [Next.js Server and Client Components](https://nextjs.org/docs/app/getting-started/server-and-client-components) · [Next.js package bundling](https://nextjs.org/docs/app/guides/package-bundling)

In an SSR application, make the first browser render match the server output. Check console messages on a direct load. Investigate time, randomness, locale, browser storage or viewport checks during render when the two outputs differ. Use a shared initial value or CSS for responsive presentation when feasible. For a browser-only enhancement, start from a stable server-compatible state, then apply the enhancement on the client and measure any flicker or extra commit. Reserve `suppressHydrationWarning` for unavoidable, localized differences. [React hydration](https://react.dev/reference/react-dom/client/hydrateRoot)

Defer a heavy editor that opens after an explicit action if initial and first-open traces support it. Give the user immediate feedback when a split chunk loads and check a cold first open on the target network. Keep the primary content and control available early. Splitting them can add a request before the user sees the page or can act. Use browser-only rendering for code that actually requires it and verify any lost server preview. [Next.js lazy loading](https://nextjs.org/docs/app/guides/lazy-loading)

## First-screen motion

- Keep the headline, main image and primary action visible and usable in their initial state. If an intro starts at zero opacity or waits for hydration, compare it with a visible initial state. Check LCP and the first action as well as visual continuity. [LCP breakdown](https://web.dev/articles/optimize-lcp)
- Isolate the animated layer. For a simple transition, try CSS `transform` or `opacity` and inspect actual frames. Large blurred surfaces, multiple composited layers, canvas or WebGL loops, and scroll effects that update React state each frame can still be expensive. Check scripting, layout, paint and frame timings on a representative device. Use `will-change` only for a demonstrated benefit on the relevant layer. [High-performance animations](https://web.dev/articles/animations-guide)
- Compare the first screen with the effect enabled and with the same content rendered without the effect. Check whether the implementation adds a client boundary, library download, font or media request, layout shift, or work before input. If a decorative background needs a heavy runtime, consider a static initial layer with enhancement after critical content is ready, and measure the first interaction while that enhancement starts.
- Verify the reduced-motion variant with the actual browser preference enabled. Preserve content, focus, functional status and controls while reducing or omitting the effect. Stop recurring work when the component unmounts and pause decorative loops offscreen when practical. [Reduced-motion media feature](https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/At-rules/@media/prefers-reduced-motion)

## Composition and rendering

Inspect subscriptions and effect dependencies before adding memoization. Keep event-driven work with the event when the framework contract permits it. Derive values directly from current inputs where possible, and keep transient state near the controls that use it. If typing in a table filter spends time recomputing a large projection or rendering expensive rows, profile the calculation and commits first. Cache the expensive calculation only when its dependencies can stay stable, and check whether the installed React Compiler already addresses it. A cheap expression with a changing input can gain little from `useMemo`. Verify with the original interaction and data size. [React useMemo](https://react.dev/reference/react/useMemo)

Consider virtualization when a trace shows many list elements dominating render or layout and the visible window is small. Check focus, scrolling, selection and find behavior for the actual list before keeping the change. A short list usually gains little from introducing a virtualizer.

When reusable UI is tied to one state implementation, consider separating state and actions from presentation. Use a provider when a concrete boundary benefits, and keep its scope and subscription cost visible. Simple components can use their existing explicit interface. [Vercel composition skill](https://github.com/vercel-labs/agent-skills/blob/main/skills/composition-patterns/SKILL.md) · [Context interface example](https://github.com/vercel-labs/agent-skills/blob/main/skills/composition-patterns/rules/state-context-interface.md)

## Optional profiling recipe

1. Confirm the lockfile versions and existing production, profile and analyzer commands. Use the available browser tools or supported local analyzer. These steps work without Vercel hosting or installing a skill, framework or analyzer.
2. Capture the slow path, change one plausible cause and repeat it. Compare repeated observations if runs vary. Include the next interaction if work moves later, and use field data when available to check whether the measured path represents real traffic. Report lab timings as lab evidence.
3. Save the candidate and baseline revisions, environment, fixture, observations and trace or profile in the permitted run location. Include a functional assertion and any remaining evidence gap. For changed UI, use the `project-verification` browser handoff and connect the traces to the same service instance, fixture and journey. Link to upstream rules and summarize their applicable ideas in project terms.
