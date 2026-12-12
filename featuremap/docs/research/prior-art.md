# Prior art (first pass, 2026-12-09)

The three reference repos are read from a local snapshot outside this repo (see `AGENTS.md`). The snapshot was updated 2026-12-09.

## pstack (Cursor; Claude port at michael-denyer/pstack-claude)

The feature map is part of `plugins/pstack/skills/create-verification-skill` and `maintain-verification-skill`.

- **Output:** `.claude/skills/verify/features/README.md` (the index) plus one file per feature. Each file has exactly four H2s: `Sub-features`, `How to get to it (user POV)`, `Driving it with <harness>`, `Gotchas`. The example is in `references/feature-map-example/`.
- **User POV only.** It says to "Keep implementation details out of the map". The map exists to *verify* behaviour.
- **Maintain loop.** One read-only subagent per feature reads the source in parallel. Then one live session drives every feature. Each pass ends as clean, changed or blocked, and ships at most one PR. Edits stay inside the skill's own directory and never touch product code.
- **Borrow:** the index plus a file per feature, user POV first, parallel readers per feature, the edit-scope rule, "never weaken a journey to make it pass", and the evidence standards.
- **Gap for us:** no technical deep dive, no call-order or data-dependency flows, no model of who uses a feature, no confidence levels, no Q&A.

## Related skills in the three repos

- mattpocock `domain-modeling`: GLOSSARY.md and ADRs, with no implementation detail in the glossary. Useful for our glossary.
- mattpocock `perfect-docs`: "one home per fact", a learning graph, and checks that examples run. Useful for the human-facing manual layer.
- mattpocock `writing-for-agents`: read it before writing any SKILL.md. Deep read of it and `perfect-docs` in [writing-for-agents-and-perfect-docs.md](writing-for-agents-and-perfect-docs.md).
- mattpocock `wayfinder`: decision tickets on a tracker.
- pstack `how` / `why`: one read-only explainer subagent.
- addyosmani `documentation-and-adrs`: drift detection between docs and code.
- addyosmani `context-engineering`: a context hierarchy.

## External

- **oaustegard code-intelligence plugin.** The closest match. Deep read in [oaustegard-code-intelligence.md](oaustegard-code-intelligence.md). Both `featuring` and `mapping-webapp` write `_FEATURES.md`. Neither writes `CODEMAP.md`, which belongs to a different skill on claudepluginhub. `_MAP.md` came from the sibling `mapping-codebases`, now deprecated because a stored map goes stale.
  - **Borrow:** features named by what a user can do, the overview written last, `path#symbol` references checked by a script that exits 0 or 1, and invariants written as testable assertions.
  - **Avoid:** flows as one free-text line, and "verified" meaning only that a vision model looked at a screenshot.
  - https://claudepluginhub.com/skills/oaustegard-code-intelligence-plugins-code-intelligence/featuring
  - https://www.skills.sh/oaustegard/claude-skills/mapping-webapp
- **DEFRA AI modernisation playbook**, a Claude Code plugin for reverse-engineering legacy systems (`DEFRA/claude-legacy-reveng-plugin`). Deep read in [defra-and-code-cartographer.md](defra-and-code-cartographer.md).
  - **Borrow:** analysts in parallel lanes, each reading only its own inputs, then a writer that reads only their outputs. Also a `Source` column on every row, and an Open Questions format.
  - **Avoid:** it drops inferred knowledge instead of labelling it, and it rebuilds everything on every run.
  - The playbook page moved to https://defra.github.io/defra-ai-modernisation-playbook/pages/reverse-engineering/tooling/claude-code/
- **code-cartographer** traces one function: its callers, its callees and its side effects. It draws a Mermaid graph and lists what not to touch. Deep read in the same file. The registry entry is now only a pointer, so we read an archived copy. Its licence is unknown, so borrow ideas but not text: https://claude-plugins.dev/skills/@majiayu000/claude-skill-registry/code-cartographer
- **DeepWiki (Cognition) and Google Code Wiki.** Hosted, organized by architecture, no confidence levels.
  - https://huggingface.co/blog/lynn-mikami/deepwiki
  - https://developers.googleblog.com/en/introducing-code-wiki-accelerating-your-code-understanding/
- **CodeWiki paper and CodeWikiBench**, where judge agents score docs against rubrics. A model for our evals: https://arxiv.org/html/2510.24428v5
- **Arazzo 1.1**, the OpenAPI workflow spec. It models call sequences, passing outputs between steps, and success criteria, which is the model for our usage-flow section: https://spec.openapis.org/arazzo/v1.1.0. Deep read and proposed notation: [usage-flow-notation.md](usage-flow-notation.md).

## Where featureMap differs

No existing tool combines all of these:
- features organized by who uses them,
- call-order and data-dependency flows,
- a technical deep dive with effect sketches,
- a confidence level on every claim,
- separate intended and actual behaviour,
- greenfield drift hooks,
- Q&A that writes back to the map.
