# Research: oaustegard code-intelligence (`featuring`, `mapping-webapp`)

A deep read of the two skills in prior-art that come closest to featureMap. Researched 2026-12-12 (beads fm-188.2).

**Source key.** `[repo]` means read this session in `oaustegard/claude-skills` at commit `1aa98a4` (`1aa98a4496c2c75009ce16413b3ff80715f41a77`, 2026-12-11). `[web]` means read this session on the listing page. `[inferred]` means our reading of the code, not something the repo says. The plugin copies under `plugins/code-intelligence/skills/` are byte-identical to the top-level skill folders (`diff -r`).

**Correction to prior-art.md.** Neither skill writes `CODEMAP.md`. Both write `_FEATURES.md`. `featuring` never wrote `CODEMAP.md`; the claudepluginhub page lists `CODEMAP.md` only under a different "similar skill" `[web]`. `_MAP.md` came from the sibling `mapping-codebases`, which is now deprecated. `mapping-webapp` used to *read* `_MAP.md` as input; since 0.4.0 it uses tree-sitting at runtime instead `[repo]`. skills.sh still shows mapping-webapp v0.3.0 `[web]`.

---

## 1. The plugin

`code-intelligence` v2.6.0 has 14 skills `[repo]`. Those that matter here:

| Skill | Role | Source |
|---|---|---|
| `tree-sitting` | AST symbol index. Scans at runtime, caches in `/tmp/treesit-cache`. Every other skill below depends on it. | `[repo]` |
| `featuring` | Writes hierarchical `_FEATURES.md` from code, plus a drift check. | `[repo]` |
| `mapping-webapp` | Writes a page-by-page `_FEATURES.md` for a web app, from code and optional screenshots. | `[repo]` |
| `exploring-codebases` | Five-step orientation: fetch, tree-sitting scan, `featuring` gather, reason. Can write `_FEATURES.md`. | `[repo]` |
| `assessing-impact` | Blast-radius report for a symbol. Clusters refs by feature when `_FEATURES.md` exists. | `[repo]` |
| `describing-products` | Separate repo of per-feature behaviour docs, event by event, verified by hand checklists. Calls `_FEATURES.md` "a good seed … not a substitute". | `[repo]` |
| `mapping-codebases` | DEPRECATED. Wrote `_MAP.md` symbol inventories per directory. | `[repo]` |

The author's reason for dropping `_MAP.md`: "A persisted map costs what a runtime scan does not — it goes stale, it needs regenerating, it gets committed, and it must be excluded from every other tool that walks the tree." `[repo]`

---

## 2. `featuring` (v0.4.0)

### Trigger

"Generate hierarchical _FEATURES.md files that describe what a codebase DOES from a user/consumer perspective, anchored to source symbols via tree-sitting." Triggers: "what does this do", "document features", "feature inventory", "_FEATURES.md". `[repo]`

### Workflow: three passes, overview last

| Pass | What happens | Source |
|---|---|---|
| 1. Orientation | Run `gather.py`. Write a one-line hypothesis: "This codebase appears to be a [X] that provides [A], [B], and [C]." It is a draft and expected to be wrong. | `[repo]` |
| 2. Detail | Per capability area: gather its symbols, read source where intent is unclear, write the section. Decide inline vs sub-file per feature. Find missed features, merges and splits. | `[repo]` |
| 3. Overview rewrite | Rewrite the overview now that all features are known: one sentence, 3–8 capability areas, a "read when" line per sub-file link. "This is the most important part." | `[repo]` |

### How features are found and named

Four questions: what can a user DO (commands, endpoints, UI actions), what problem does it solve, what are the main workflows, what invariants does the code enforce. `[repo]`

Boundary heuristics: entry points map about 1:1 to features; public non-helper functions are feature surfaces; type hierarchies are cohesive features; constant clusters hint at features (timeouts → retry); import clusters co-implement a feature. Skip logging, error handling, internal utilities and tests unless they are the product. `[repo]`

Naming is by capability, never by file. Good: "**Memory Storage** — Persist observations across sessions …". Bad: "**memory.py** — Contains `remember()`, `recall()` …". `[repo]`

Hierarchy is by capability, not folder:

| Signal | Action |
|---|---|
| ≤6 key symbols, self-contained | Inline in root |
| >6 key symbols or clear sub-capabilities | Own sub-file |
| Spans many files but is one capability | Inline ("breadth ≠ complexity") |
| Infrastructure | Inline briefly |

`[repo]`

### Output shape

Root file `_FEATURES.md`, sub-files `<dir>/_FEATURES.md` with the same format, recursively. `[repo]`

```markdown
# Features: remembering

> One-sentence description.

**Capability areas:**
- **Memory Operations** — store, retrieve, evolve → [details](scripts/_FEATURES.md)
- **Boot Sequence** — load identity and ops at conversation start

## Memory Operations
This area is documented in detail in [scripts/_FEATURES.md](scripts/_FEATURES.md).
Read it when working on storage, retrieval, memory lifecycle …

## Boot Sequence
Load identity and ops at conversation start. …

**Key symbols:**
- `scripts/boot.py#boot` — Main entry point. Loads profile + ops …

**Workflow:** `boot()` calls `_exec_batch` to load profile and ops in one HTTP request, …

**Constraints:** …
```

Rules: `file#symbol` refs relative to repo root; 2–6 key symbols per feature; Workflow and Constraints only when they exist; "No source code … it's a map, not a mirror"; sub-files link back with `← [Root features](../_FEATURES.md)` and must be self-contained. `[repo]`

### Flows

There is no flow notation. "Tracing end-to-end flows" is one optional prose line, `**Workflow:**`, e.g. "`recall(...)` queries FTS5 with BM25 ranking, applies tag/type/confidence filters, orders by composite score … and returns `MemoryResultList`." No call order as data, no inputs and outputs per step, no consumers. `[repo]`

### Tooling

- **`gather.py`** builds the agent's input. Output sections: Complexity Assessment, Directory Structure, Entry Points, Public API, Types & Data Structures, Key Source Excerpts, Import Graph. Symbols are bucketed by name (`main`, `cli`, `run`, `serve`, `app` … = entry point; leading `_` = internal). Source excerpts are picked by a score and fit to `--source-budget` (default 8000 chars). `--area DIR` scopes to a sub-area. `[repo]`
- **`--orient`** prints only the header, about 115 lines instead of 5,697 on a 71k-line repo. Use it when you are not writing the file. Full mode prints its own line count first when over 400 lines. `[repo]`
- **Complexity:** `needs_hierarchy` when public symbols > 20 or more than two directories hold ≥6 public symbols. So the split *suggestion* is folder-based even though the rule says it should not be. `[repo]`
- **`check.py`** is the drift check. It parses every `` `path#symbol` `` under each `##` heading and resolves it with tree-sitting. Reports: broken refs (exit 1), moved symbols (found elsewhere by name), dead features (all refs gone), uncovered public symbols, orphan `_FEATURES.md` files, broken sub-file links. Exit 0/1 for CI or pre-commit. `[repo]`

### Freshness

Three layers: `check.py` detects, a CLAUDE.md snippet tells agents to run it and to add new public APIs to a section, and a fix is "surgical" ref updates. Full regeneration is "the nuclear option … Prefer targeted updates — they're cheaper and preserve hand-written narrative." The author calls uncovered symbols "advisory, not enforced" and points to `generating-lattice` for strict two-way tracing. `[repo]`

### Confidence and evidence

None. Every claim has the same weight. The only evidence is the symbol anchor, and the check only proves that the symbol *exists*, not that the prose about it is still true. `[repo]` for the format, `[inferred]` for the gap.

### Size and context

Progressive disclosure: root plus "read when" links, sub-files only when needed. `--orient` and `--source-budget` cap what the agent reads. No subagents and no per-feature parallelism. `[repo]`

---

## 3. `mapping-webapp` (v0.5.0)

### Trigger

"Generate behavioral/feature documentation for web apps using code-first analysis. … Triggers on 'map features', 'document app behavior', 'feature inventory', 'what does this app do'." `[repo]`

### Workflow: a Python pipeline that calls the Claude API

The agent runs `featuremap.py --app-url URL --codebase PATH [--code-only]`. The script itself calls the Messages API (default `claude-sonnet-5-5`, `max_tokens` 2000). The agent does not write the prose. `[repo]`

| Phase | What happens | Source |
|---|---|---|
| 1. Discover | Pages from code: HTML files from the tree-sitting scan, Next.js `pages/` and `app/`, SvelteKit `+page.svelte`, plus `--routes`. Skips `_app`, `[slug]` and 404/500. Browser crawl via webctl is a fallback. | `[repo]` |
| 2. Analyze | Per page: find source by filename match on the route (≤8 files, ≤15,000 chars, truncated), add tree-sitting directory overviews for dirs whose names match route segments, send one text prompt. | `[repo]` |
| 3. Verify (optional) | Screenshot and accessibility tree via webctl, sent to the vision API to "verify/enrich". Skips error, gated and redirect pages. Falls back to the code text. | `[repo]` |
| 4. Assemble | Write one `_FEATURES.md` with a status summary and a source badge per page. | `[repo]` |

### How features are found and named

A feature is a **page** (a route). Title is `<label> (`/route`)`. There are no capability areas, no cross-page flows and no API-level features. `[repo]`

### Output shape

```markdown
# _FEATURES.md — App Name
Generated: 2026-03-22T12:00:00+0000
App URL: https://example.com

## Feature Inventory

### Status Summary
- **Documented:** 45 pages
  - Code-analyzed: 40
  - Visually verified: 5
- **Gated (auth required):** 2 pages

### Page Title (`/route`)
> *Derived from source code analysis*

**What the user sees:** …
**Interactions:**
- Button "X" → does Y
**Invariants:**
- Rule 1
**Code:** `src/page.html` :1
```

Other files: `_FEATURES_MANIFEST.json` (per page: screenshot hash, description, source, gated flag), `GATED_PAGES.md` (manual capture steps for auth pages), `screenshots/*.png`. `[repo]`

The prompt asks for **Invariants** as "testable assertions … What must always be true for this page to be correct?" and says "do not speculate about features not present in the source." `[repo]`

### Confidence and evidence

A three-value source badge per page: `code` ("Derived from source code analysis"), `verified` ("Verified via screenshot + accessibility tree"), `failed`. Plus a `GATED` status. This is the only confidence signal in either skill. `[repo]`

### Freshness

`--incremental` uses the manifest. Code analysis skips any page that already has a description, so **a page whose code changed is not re-analyzed**. Vision skips pages whose screenshot hash is unchanged. No code hash, no ref check, and the plugin's own table lists its drift detection as "None". `[repo]` for the code, `[inferred]` for the consequence.

### Size and context

Batches by detected environment: 4 pages on claude.ai, 12 on Claude Code on the web, unbatched locally. A checkpoint after each batch lets a run survive a dropped conversation. Per-page source is truncated at 15,000 chars. `[repo]`

### Auth

Gated pages are detected by regex on the accessibility tree (`sign in`, `log in`, `password`, `403 forbidden` …), marked `GATED`, and handed to a human with written steps. No login automation. `[repo]`

---

## 4. Weaknesses

| Weakness | Skill | Source |
|---|---|---|
| Flows are one free-text line. No step order as data, no inputs and outputs, no consumers. | featuring | `[repo]` |
| No confidence per claim. The check proves anchors exist, not that the prose is true. | featuring | `[inferred]` |
| Split suggestions come from folder symbol counts, against its own "folder ≠ feature" rule. | featuring | `[repo]` |
| Entry points are guessed from names (`main`, `run`, `app`). Route handlers registered by decorator or config are missed unless the agent finds them. | featuring | `[repo]` |
| `moved` resolves by bare name anywhere in the repo, so a common name can hide a broken ref. | featuring check | `[repo]` |
| A ref with no `#` (e.g. `` `scripts/turso.py` ``, used in the example itself) is never checked. | featuring check | `[repo]` |
| "Feature" = page. No back end, no API calls, no cross-page journeys. | mapping-webapp | `[repo]` |
| Source lookup is filename matching on the route segment. Weak on SPAs and on legacy code with odd names. | mapping-webapp | `[repo]` |
| Incremental mode never re-analyzes a page whose code changed. No drift check. | mapping-webapp | `[repo]` |
| Prose is written by a scripted API call with an API key, outside the agent session. Hard to steer, costs extra. | mapping-webapp | `[repo]` |
| "Verified" means a vision model looked at a screenshot, not that a journey was driven. | mapping-webapp | `[repo]` |
| Both use the name `_FEATURES.md` for different shapes, so `check.py` would parse a mapping-webapp file wrongly. | both | `[inferred]` |
| Legacy depth is shallow. No "intended vs actual", no open questions, no unknowns list. | both | `[inferred]` |

---

## Borrow

1. **Overview last.** Write a hypothesis first, then features, then rewrite the index. The index is the entry point for every session.
2. **Capability, not folder.** The good/bad naming example and "breadth ≠ complexity" go straight into our writing rules.
3. **Index plus per-feature files with "Read when …" lines.** Progressive disclosure that also matches pstack's index-plus-files layout.
4. **Symbol anchors as `path#symbol`** in every technical section, and a stdlib-or-AST **check script** with exit codes: broken, moved, dead feature, uncovered public symbol, orphan file. Run it in the maintain loop and in CI.
5. **Targeted repair over regeneration**, to keep hand-written narrative.
6. **A cheap orientation mode** (`--orient`, about 115 lines) separate from the full inventory, and a source budget.
7. **Invariants as testable assertions** per feature. They become checks in the generated `verify` skill.
8. **A source badge** per entry (code-derived, live-verified, blocked/gated). Extend it to a confidence level per claim.
9. **Gated surfaces handed to a human** with written steps, recorded as such rather than silently skipped.
10. **Checkpoint manifest** so a long run survives a dropped session.
11. `describing-products`' **fixed skeleton per document** and **one bug-triage file** for suspected defects found while mapping.

## Avoid

1. **Calling the Claude API from scripts** for the prose. Let the session (and subagents) write it.
2. **"Feature = page"** or "feature = file". A feature can span pages, endpoints and services.
3. **Flows as a free-text sentence.** We need ordered steps with inputs, outputs and consumers.
4. **Incremental by "already has a description".** Refresh by what changed in code, not by what exists.
5. **"Verified" from a screenshot alone.** Verified means a journey was driven live.
6. **Name-only checks** (`moved` by bare name, entry points by name). Use file-qualified matches and report ambiguity.
7. **Persisting a structural inventory** (the `_MAP.md` lesson). Store only the semantic layer; derive structure at run time.
8. **A generic filename** like `_FEATURES.md` that another tool may own. Keep everything under `docs/feature-map/`.

## Open questions for featureMap

- **fm-xl0.1 (directory layout).** Do we nest sub-areas (`docs/feature-map/<area>/<feature>.md`) like featuring's recursion, or keep one flat folder of features with areas only in the index? What is our split rule (featuring uses >6 key symbols)?
- **fm-xl0.1.** Where does the drift-check state live: a manifest JSON beside the map (like `_FEATURES_MANIFEST.json`), front matter in each file, or nothing persisted?
- **fm-xl0.1.** Does the map keep a root `README.md` index with "Read when" lines, and does it double as pstack's `features/README.md` for the `verify` skill, or are they two files?
- **fm-188.4 (usage-flow notation).** featuring's `**Workflow:**` line is the baseline to beat. Should each Arazzo-style step name its anchor (`path#symbol`) so `check.py`-style resolution covers flows too?
- **fm-188.4.** Should a flow step carry the `code` / `verified` badge itself, so one flow can be partly live-verified?
- **fm-188.4.** Should featuring's "Constraints" and mapping-webapp's "Invariants" become Arazzo-like success criteria on steps, or stay a per-feature list?
- Do we adopt `path#symbol` as is, or a form that also handles methods (`path#Class.method`) and non-code anchors (routes, config keys, SQL tables)?
- What counts as "uncovered": every public symbol (noisy on legacy code) or only entry points such as routes, CLI commands and handlers?

---

## Sources

- `oaustegard/claude-skills` at `1aa98a4`: `featuring/` (SKILL.md, README.md, CHANGELOG.md, `_FEATURES_example_root.md`, `_FEATURES_example_sub.md`, `scripts/gather.py`, `scripts/check.py`); `mapping-webapp/` (SKILL.md, CHANGELOG.md, `scripts/*.py`); `mapping-codebases/SKILL.md`; `exploring-codebases/SKILL.md`; `assessing-impact/SKILL.md`; `describing-products/SKILL.md` and `references/document-template.md`; `plugins/code-intelligence/.claude-plugin/plugin.json`. https://github.com/oaustegard/claude-skills
- https://claudepluginhub.com/skills/oaustegard-code-intelligence-plugins-code-intelligence/featuring (`[web]`, last commit shown as 2026-08-22)
- https://www.skills.sh/oaustegard/claude-skills/mapping-webapp (`[web]`, shows v0.3.0)
