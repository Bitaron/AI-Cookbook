# Flow renderer

`scripts/render_flows.py` turns the map's Arazzo-lite usage flows into Mermaid diagrams. It implements "Visual presentation" in [research/usage-flow-notation.md](research/usage-flow-notation.md), section 4 (beads fm-2hr.7). The flow YAML is the only source of truth. Each diagram is a render of it, so nobody edits a diagram by hand.

## Run it

```bash
python3 scripts/render_flows.py docs/feature-map            # render, writes files
python3 scripts/render_flows.py docs/feature-map --check    # change nothing; exit 1 if stale
```

- Needs Python 3.9+ and PyYAML (`pip install pyyaml`, or `uv run --with pyyaml python scripts/render_flows.py …`).
- Paths can be files or folders, and folders are searched recursively. The default path is `docs/feature-map`.
- Exit codes: 0 means OK. 1 means stale (only with `--check`). 2 means an invalid flow or bad usage.
- Problems that block rendering are errors: a missing `flow:` or `steps:`, a step without an `id`, a duplicate step id or flow id, or a step with other than exactly one of `call`, `op`, `flow`, `send`, `receive`.
- Everything else is a warning on stderr: missing or unknown `evidence`, a `$steps.X` reference to a step that is not earlier, an undeclared `$inputs.X`, or a `goto` to an unknown step.

## What it reads and writes

| Input | Output |
|---|---|
| A `*.md` file: each top-level fenced `yaml` block whose first key is `flow:` (fence at column 0; blocks quoted inside a longer fence are skipped) | A generated `mermaid` `sequenceDiagram` block right under the flow block, between `<!-- featuremap:diagram flow=<id> … -->` and `<!-- /featuremap:diagram -->`. Re-running replaces it in place |
| A `*.flow.yaml` sidecar (one flow per YAML document, separated by `---`) | A sibling `*.flow.md` holding its diagrams |
| All flows found | An index page (default `flows.md` in the first folder given; `--index FILE` or `--no-index`) with the **flow graph** and the **evidence coverage** view, plus a coverage table |

Generated files start with `<!-- featuremap:generated`, and the renderer never reads them as input.

The renderer supports both the fenced block and the sidecar. The map itself uses only the fenced block, in each feature's `flows.md` ([spec/map-layout.md](spec/map-layout.md#feature-folders), fm-xl0.1); sidecar support stays for tests and other callers.

## Decision: generated diagrams are committed

**Decided 2026-12-12 (fm-2hr.7).** Rendered diagrams are committed next to their flow. They are not built only at render time, for three reasons:

- The map's readers include people browsing the target repo on GitHub, where a `mermaid` block renders but nothing runs a build step.
- An agent reading the map cold gets the picture, and the call order behind it, without running a tool.
- Staleness is cheap to catch: `--check` re-renders in memory and compares byte for byte. That flags a diagram older than its flow, a hand-edited diagram, and a missing diagram, and it is what the drift hook (fm-2hr.1) and CI should run. Comments and formatting in the YAML do not count as changes, because the render is built from the parsed data.

The cost is generated text in diffs. That text stays inside the marked blocks and the generated index, so it is easy to skip in review.

## How a flow maps to the picture

The table follows the notation note. Additions made in this bead are in **bold**.

| Flow element | Rendered as |
|---|---|
| `consumers` | the left-hand actor, named after all consumers (`web app, mobile app`); `client` if none |
| **flow-level `service`** | the default lane for steps without their own `service` (`app` if absent) |
| step `service` | one participant lane per service, in order of first use |
| `call:` / `op:` | request arrow `->>`: `id · METHOD path (hand-offs) [Evidence]` |
| `with` values from `$steps.X.outputs.Y` (also inside `{}`) | the hand-off `field ← X.Y`; the `body.`/`header.`/`path.` prefix is dropped; constants and `$inputs` are left off |
| `expect` + `outputs` | reply arrow `-->>`: expected status (`$statusCode == N` gives `N`, other status conditions read `status < 300`, otherwise `ok`) then `· output names` |
| `on_success` / `on_failure` | `alt`/`else` branches in order (first match wins). On-success branches read `status · when`; a plain success branch follows unless an unconditional `on_success` makes it unreachable. Failure branches read the `when` (a bare status code if it is `$statusCode == N`). Actions: `end · reason`, `→ step`, `retry ≤limit after Ns` |
| `send:` / `receive:` | async arrow `-)` from consumer to lane, or from lane to consumer for `receive` (outputs shown on it) |
| step `flow:` (sub-flow) | `Note over`: `id · ↪ flow <id>` |
| **flow-level `depends_on`** | a first note: `after flow <ids>` |
| `evidence` | a translucent `rect` band per step (Verified green, Traced blue, Inferred amber, Unknown grey) and a `[Evidence]` text tag, so it reads without colour too. A missing or unknown value is shown as Unknown |

The index page:
- **Flow graph** (`flowchart LR`): one node per flow, grouped into a subgraph per feature file. `depends on` and sub-flow (`step <id>`) edges point at other flows. A referenced flow that is not in the map is drawn red and dashed. `requires` entries become dotted edges to shared rounded nodes.
- **Evidence coverage**: each flow is coloured by its weakest step, with a table of step counts per evidence level and the `checked` commit.

Labels are escaped with Mermaid entity codes (`#35;` for `#`, `#59;` for `;`, `#lt;`, `#gt;`, `#quot;`).

## Tests

```bash
python3 -m unittest discover -s tests       # golden files, --check, errors, labels
tests/mermaid_check.sh tests/fixtures/expected   # every block parses in mermaid-cli
```

- `tests/fixtures/map/` holds the research note's example flow (`notes.md`), a flow with a sub-flow, `op:`, `on_success`, `receive:` and a missing evidence tag (`archive.md`), and a sidecar with `send:` (`accounts.flow.yaml`).
- `tests/fixtures/expected/` is the reviewed output. When a rendering change is intended, regenerate it and look at the diff.
- `mermaid_check.sh` uses `npx @mermaid-js/mermaid-cli` (11.4.2 by default, `MMDC_VERSION` to change it), which downloads a headless Chromium on first use.
- All five fixture diagrams rendered on 2026-12-12 and were checked by eye.
