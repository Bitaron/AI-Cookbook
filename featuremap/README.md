# featuremap

**Status: design phase. There are no usable skills yet.**

A Claude Code plugin (other agent harnesses later) that builds and maintains a **feature map** of a software system, for humans and agents alike. For each feature, the map answers:

- **What is it, and who uses it?** People, other services, or both, and how each one reaches it. It reads like a user manual.
- **How is it used?** The order of calls, which inputs each step needs, and which earlier outputs feed it.
- **What does it depend on?** Data that must exist first, and the other features and services it relies on.
- **How does it work inside?** The code path from entry point to data and side effects, where to observe it, and where to fake its dependencies.
- **How sure are we?** Every claim is marked *verified* (we ran it), *traced* (cites the code it comes from), *inferred*, or *unknown*. Each entry records the commit it was last checked against, The source code is the source of truth: the map always describes what the code does and is updated to match it.

It is built for two situations:
- **Legacy code,** where nobody is left to ask. It discovers features from every way into the system.
- **Greenfield code,** where the map grows with each change and a hook warns when an entry goes stale.

Usage flows are written as Arazzo-lite YAML, and `scripts/render_flows.py` turns them into Mermaid sequence diagrams, a flow graph and an evidence coverage view ([docs/flow-renderer.md](docs/flow-renderer.md)).

Planned skills:
- `featuremap-discover`: map an existing codebase.
- `featuremap-ask`: answer questions from the map.
- `featuremap-update`: keep an entry current as the code changes.
- `featuremap-maintain`: audit the map for drift.

## Background

- [Map layout](docs/spec/map-layout.md) and [evidence model](docs/spec/evidence.md): the format spec, so far.

- [Prior art](docs/research/prior-art.md): pstack's feature map, existing code-mapping plugins, DeepWiki and Code Wiki, and the Arazzo workflow spec.
- [Refactoring and Working Effectively with Legacy Code](docs/research/books-refactoring-and-legacy-code.md): what the two books mean for the design.

Work is tracked with [beads](https://github.com/gastownhall/beads). Run `bd ready` in this folder to see what's next. Agent instructions are in [AGENTS.md](AGENTS.md).
