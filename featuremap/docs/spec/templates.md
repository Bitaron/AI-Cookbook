# Spec: file templates

This spec sets the sections inside each hand-written map file: the three files of a feature folder and the root files. It decides beads fm-xl0.2. Which files exist and where they live comes from [map-layout.md](map-layout.md); how claims are tagged comes from [evidence.md](evidence.md).

**Source of truth:** the target's source code. Every section describes what the code does, never what it should do ([evidence.md](evidence.md#source-code-is-the-source-of-truth)).

**Status:** proposed 2026-12-12. The defaults below were chosen by the implementing agent from the research notes and the user's notes on fm-xl0.2. Each carries its reason, so a reviewer can reverse one choice on its own.

The fill-in files are in [templates/feature-map/](templates/feature-map/), laid out exactly like a map. To start a map, copy that folder to `docs/feature-map/` in the target repo. To add a feature, copy `features/FEATURE-ID/` to `features/<feature-id>/`. This spec is the rulebook for what goes in each section. The templates only show the shape.

## Filling a template

- **Placeholders** are written `{{name}}`. In YAML they are quoted (`"{{commit}}"`), so a template still parses.
- **Guidance comments** start with `<!-- fill:` and say what a section needs. Delete each one when its section is written.
- **A filled file contains no `{{` and no `<!-- fill:`.** The map check fails on either, so a half-filled template is never mistaken for a finished file.
- **Example rows** in tables use placeholder text. Replace them; never leave a placeholder row.
- **Headings are fixed.** Keep every H2 and H3 of the template, in the template's order, and add no other H2. A skill and the drift check find sections by heading, so a renamed heading is a missing section. Inside a section, add whatever H4s, bullets or tables the content needs.

## Empty sections

A section with nothing to record is never left blank and never deleted (DEFRA's rule, kept by [map-layout.md](map-layout.md#feature-folders)). It holds one line that starts with `None:`, gives the reason, and carries a tag like any claim:

```markdown
## Config and flags

- None: no config key, environment variable or flag is read on this feature's code path. [Traced: src/notes/NoteController.java#NoteController.create, src/notes/NoteService.java#NoteService.save]
```

A `None:` line is a claim that something is absent, so it is tagged with how far the absence was checked. "The code path was read end to end and nothing was found" is Traced, citing the path. "Nothing turned up in a search" is Inferred, with the search as its basis.

**Why `None:`:** one fixed word lets the drift check tell "checked and empty" from "never filled in", and lets the coverage view count empty sections as covered.

## Feature `README.md`: the user view

Reader: someone using the feature, and the verify skill. This file follows pstack's feature-entry contract exactly. It holds no implementation detail: no paths, classes, tables, config keys or code anchors. Traced claims here are written `[Traced]`, and their anchors live in `internals.md` ([evidence.md](evidence.md#writing-a-tag)).

| Part | Holds | Rules |
|---|---|---|
| Front matter | `feature`, `view: user`, `checked`, `area` | As in [map-layout.md](map-layout.md#front-matter) |
| H1 and one paragraph | The feature named as a user goal, then what a user can do with it and which actors use it | The paragraph ends with one tag. Actor names link to `actors.md` |
| Views line | Links to `flows.md` and `internals.md` | Plain text under the paragraph, not a heading, so pstack's four H2s stay exact |
| `## Sub-features` | One bullet per sub-feature: `` `<sub-id>` `` and one line on the behaviour a user sees | Ids follow [map-layout.md](map-layout.md#ids-and-names). Each bullet is tagged. Eight at most, or split the feature |
| `## How to get to it (user POV)` | Every way a user or calling system reaches the feature: a button, a key, a URL, a CLI command, an API call, a queue message | One bullet per entry point, naming the actor who uses it. An entry point missing here is a gap the verify skill cannot see, so list them all |
| `## Driving it with <harness>` | `Preconditions:`, then one labelled bullet per characterization recipe | Each recipe pairs a user action, the exact harness command and the observable result, as pstack writes them. The tag covers the observed result. `<harness>` is the name of the verify skill's driver |
| `## Gotchas` | Traps that waste or invalidate a run, preconditions the harness could not meet (harness gaps), and what the app really does where a user-facing doc says otherwise | One bullet each. A harness gap names its unmet precondition and the run id that hit it |

**Why the views line is not a heading:** pstack's contract says exactly four H2s, and the verify skill reads this file as its recipe. A plain line keeps the contract and still lets a reader move to the other views.

**When the feature has no harness yet:** the `Driving it with <harness>` heading keeps the literal `<harness>` until a verify skill exists, and the section holds `Preconditions:` with the baseline only, and a `None:` line saying no recipe has been written. All claims in the file are then Traced at best.

## Feature `flows.md`: usage flows and dependencies

Reader: someone integrating with the feature, such as an API client or another service.

| Part | Holds | Rules |
|---|---|---|
| Front matter | `feature`, `view: flows`, `checked` | |
| H1 | `<Feature name>: flows and dependencies` | |
| `## Usage flows` | One H3 per flow: one or two sentences on who runs it and why, the fenced `yaml` flow block, and the generated diagram under it | Flow format and fields: [research/usage-flow-notation.md](../research/usage-flow-notation.md). Every step has `code:` and `evidence:`. The diagram block is written by `scripts/render_flows.py`; never edit it by hand. A feature reached only through a UI with no API still gets a flow when the order of steps matters, written with `op:` steps |
| `## Dependencies` | Three H3s, each a list of tagged bullets | See below |

**Dependencies**, each H3 always present (with a `None:` line when empty):

- `### Data that must exist first`: each entity this feature reads or needs, linked to its `entities.md` entry, the state it must be in, and the feature that puts it there. This is the feature-level list. A flow's `requires:` names entries from this list, so the two never disagree.
- `### Features`: other features this one relies on, each a link to that feature's `README.md`, with what is relied on. Flow-level `depends_on` covers order between flows; this covers everything else, such as a shared session or a setting another feature writes.
- `### Services`: each external system this feature calls, linked to its `systems.md` entry, and what this feature uses it for. How to fake it is not repeated here; it lives in `systems.md`.

**Why flows come first:** an integrator reads the call order first and the dependencies when a call fails. The flow graph in the root `flows.md` already shows cross-feature order.

## Feature `internals.md`: the technical deep dive

Reader: someone changing the feature. Every claim cites code anchors ([map-layout.md](map-layout.md#code-anchors)). The sections follow the books note ([§3.4 to 3.6](../research/books-refactoring-and-legacy-code.md#3-what-this-means-for-featuremap)).

| Part | Holds | Rules |
|---|---|---|
| Front matter | `feature`, `view: internals`, `checked` | |
| H1 | `<Feature name>: internals` | |
| `## Entry points` | A table with one row per sub-feature and entry point: `Sub-feature`, `Way in`, `Handler`, `Pinned by` | Below |
| `## Code path` | A numbered list from entry point through handlers and services to data access, one step per line, each tagged | Follow the main path. Branches that matter get a nested list |
| `## Effect sketch` | A table: `Effect`, `Kind`, `Where`, `Evidence` | Below |
| `## Interception and pinch points` | A table: `Point`, `Kind`, `Where`, `What you can observe there`, `Covers` | Below |
| `## Seams` | A table: `Dependency`, `Seam`, `Where`, `How to fake it` | Only seams special to this feature. Below |
| `## Config and flags` | A table: `Key`, `What it changes here`, `Default`, `Evidence` | Keys use the anchor forms for config and `env:`. A flag that hides a whole sub-feature says which |
| `## Change risks` | Bullets: what makes this feature risky to change | Below |
| `## Docs that disagree with the code` | The table from [evidence.md](evidence.md#docs-that-disagree-with-the-code) | Rules there |

**Entry points.** This table is what makes a bare `[Traced]` in the user file legal ([evidence.md](evidence.md#writing-a-tag)), so every sub-feature id in `README.md` has at least one row.
- `Sub-feature` is the id in backticks, with an HTML anchor (`<a id="create-save"></a>`) on its first row, so other files can link `internals.md#create-save`.
- `Way in` is the entry point in anchor form: a route, a CLI command, a UI component, a queue topic.
- `Handler` is the tag for the row: `[Traced: <anchor of the code that handles it>]`. The anchor is the tag, so it is not written twice.
- `Pinned by` is the test that asserts this sub-feature's behaviour, in the test anchor form, or `none`. Only a test that asserts the behaviour counts ([evidence.md](evidence.md#coverage-as-a-confidence-signal)).

**Effect sketch.** Trace forward from each entry point and list everything the feature changes or produces (WELC ch. 11 and 16).
- `Kind` is one of `return`, `argument` (a mutated parameter), `global` (static, singleton or shared in-memory state), `persistence` (a store write), `I/O` (file, network, mail, log that someone reads), or `event` (a message or event published).
- `Where` is the anchor of the code that causes the effect. For `persistence`, add the store object (`db:notes`).
- `Evidence` is the tag. An effect a run observed can be Verified; the rest are Traced at best.

**Interception and pinch points.** `Kind` is `interception` (a place where this feature's behaviour can be observed) or `pinch` (a narrow point that covers several effects, where one test would characterize most of the feature). `Covers` lists the sub-feature ids or effects visible there. The verify skill and future tests hook in at these points. Each row ends with its tag in the `Where` cell, as `[Traced: <anchor>]`.

**Seams.** A seam is a place where a dependency can be swapped without editing the code that uses it (WELC ch. 4). System-wide seams (the database, the mail service) live in `systems.md` and are only linked from here, in one line under the table. This table lists seams that belong to the feature: an injected clock, an id generator, a feature-local interface, a strategy chosen by config. `Seam` is `config`, `dependency injection`, `interface`, `link` (swapping a module or library at build or load time) or `preprocessing`. The tag goes in the `Where` cell.

**Change risks.** What a person changing this feature should know before they start, not a judgment of the code. Write each risk as a fact with its tag:
- shared mutable or global state that other features also touch (link those features);
- effects with no interception point, or sub-features with `Pinned by: none`;
- code this feature shares with many other features (the matrix, fm-xl0.4, shows the spread);
- a refactoring that would make the feature easier to change, filed in `open-questions.md` with kind `refactoring` and linked here by id. featureMap never applies it ([AGENTS.md](../../AGENTS.md)).

**Why no "Intended vs actual" section:** the user decided on 2026-12-12 that the code is the source of truth. Docs that disagree are listed as leads, and never change a claim.

## Root files

Each root file starts with front matter holding `checked:` only, then an H1, one sentence on what the file holds, and one H2 per entry. An entry's H2 is its name, so its anchor (`actors.md#applicant`) is stable and linkable. Entry ids are kebab-case.

| File | Each entry holds | Linked from |
|---|---|---|
| `README.md` (index) | Not entries: the sections listed in [map-layout.md](map-layout.md#the-index-readmemd), in that order | Everything starts here |
| `glossary.md` | **Term** (exactly as spelled), **Means** (one sense), **In code** (anchors where the term appears), **In the UI or docs** (where users meet it), **See also** | Any file that uses the term, on its first use |
| `actors.md` | **Kind** (`person` or `system`), **Who** (role, or calling service), **Uses** (features, each with its way in), **Reaches it through** (UI, API, CLI, queue) | Feature user files, flow `consumers` |
| `entities.md` | **Stored in** (`db:` anchor or file), **Defined in** (anchor), **Lifecycle** (who creates, reads, changes, deletes it, by feature), **States** (each state and the feature that moves it there) | Feature `flows.md` data dependencies |
| `systems.md` | **What it is**, **Used for**, **Used by** (features), **Called from** (anchors), **Seam** (kind, where, how to fake it in a run) | Feature `flows.md` services, `internals.md` seams |
| `open-questions.md` | One H2 per question, `Q<n>: <short title>`, with **Kind** (`question` or `refactoring`), **Feature**, **Status** (`open` or `answered <date>`), **Found** (with anchors), **Why it is unclear**, **Question** (the one direct question that settles it), and once answered **Answer** and **Source** | `[Unknown: Q<n>]` tags, change risks |

Every fact in a root entry is a tagged bullet, as in feature files. A closed question stays in the file with its answer, so an old `Q<n>` link still resolves ([map-layout.md](map-layout.md#ids-and-names)).

**Headings in root files.** In the entry files (`glossary.md`, `actors.md`, `entities.md`, `systems.md`, `open-questions.md`) the template's H2 is one example entry: repeat it once per entry and replace the example. The fixed-heading rule applies to the bold field labels instead: each entry keeps every label, in the template's order, and a field with nothing to record holds a tagged `None:` line. In the index, the H2s are fixed as in feature files, with one exception: `## Renamed features` is deleted while there are no renames ([map-layout.md](map-layout.md#the-index-readmemd)).

**Empty entry files.** A file with no entries yet (no external systems, no open questions) keeps its front matter, H1 and sentence, and holds one tagged `None:` line in place of the entries.

**Open-question fields are not claims.** **Kind**, **Status**, **Why it is unclear**, **Question**, **Answer** and **Source** describe the question, not the system, so they carry no tag. **Found** states what the code does, so it is tagged.

**The index.** Its opening paragraph and each System story paragraph end with one tag. `## Feature entry contract` and `## Map conventions` are written by the template and kept as they are; they describe the map, not the system, so they carry no tags. With no verify skill yet, `## Baseline preconditions`, `## Driving conventions` and `## Proof and skip reporting` each hold a `None:` line saying no harness exists.

**Generated files have no template.** `flows.md` and `matrix.md` are written by their scripts. The template folder also ships the map's `.gitignore` ([map-layout.md](map-layout.md#scratch-and-ignored-files)).

**Answers are leads.** An answer from a person goes in the question's **Answer**, and the claims that cited it are re-checked against the code. An answer about something the code cannot show (why a feature exists, who calls it from outside, which config runs in production) may support a claim on its own, tagged `[Inferred: answer to Q<n>]`.

## Decisions taken here

| Question (source) | Decision |
|---|---|
| Where do templates live? | `docs/spec/templates/feature-map/`, mirroring the map tree, so a skill copies a folder rather than assembling files |
| Placeholder syntax? | `{{name}}`, quoted in YAML; guidance in `<!-- fill: -->` comments. The check fails on either in a filled file |
| How does an empty section say why? (fm-xl0.2 notes) | A tagged `None: <reason>` line |
| How do links from the user file reach other views without breaking pstack's four H2s? | A plain views line under the opening paragraph |
| Which file holds dependencies? (map-layout.md) | `flows.md`, as three fixed H3s. Flow `requires:` names entries from them |
| How is the effect sketch written? (books §3.4) | A table of effects with a fixed `Kind` list, plus a numbered code path. No hand-drawn diagram, since it cannot be tagged or checked |
| Where are seams recorded? (books §3.6, map-layout.md) | System seams in `systems.md`, feature-only seams in `internals.md` |
| Where is the risk register? (map-layout.md, DEFRA 6) | `internals.md` → `Change risks`, written as facts, never as a verdict on the code |
| Does a feature file list its open questions? | No. Its `[Unknown: Q<n>]` tags and the **Feature** field in `open-questions.md` already link them both ways |
| How are root entries shaped? (map-layout.md) | One H2 per entry with fixed bold field labels, each a tagged bullet; the template's H2 is an example to repeat |
| Are open-question fields tagged? | Only **Found**. The others describe the question, not the system |
