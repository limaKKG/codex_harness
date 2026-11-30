# Architecture

The [editable model](architecture.json) records service boundaries, Mermaid diagrams and decisions. The [rendered HTML view](site/index.html) opens locally without a server, and the [Markdown overview](site/overview.md) is readable on GitHub.

Review the model when the controller, native workflow or optional engines change. Update the source paths and distinguish proposed designs from implemented behavior, then run:

```bash
./team architecture render
./team architecture check
```

Install the optional renderer once with `./team architecture setup`. A clean drift check proves that the rendered files correspond to the declared sources and model. A reviewer must still verify that the diagrams describe the service accurately. See [integrations](../INTEGRATIONS.md) for the engine versions and [verification](../VERIFICATION.md) for executed checks.
