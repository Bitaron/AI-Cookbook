# Research: DEFRA reverse-engineering plugin and code-cartographer

Two legacy reverse-engineering tools, read for their deliverable shapes and discovery techniques. Researched 2026-12-12 (beads fm-188.3).

- **DEFRA `claude-legacy-reveng-plugin`**, the Claude Code plugin behind the DEFRA AI modernisation playbook.
- **code-cartographer**, a single Claude skill for mapping call stacks, side effects and risk in untested code.

**Source key.** `[repo]` means read this session from the repo and commit listed below. `[web]` means read from a live web page this session. `[inferred]` means my reading of the material, not stated in it.

| Source | Repo | Commit read |
|---|---|---|
| DEFRA plugin | `DEFRA/claude-legacy-reveng-plugin` | `e56df3cd056c0630779eabc0fb4a4c1cafc2ae67` (2026-04-28) |
| DEFRA playbook site | `DEFRA/defra-ai-modernisation-playbook` | `cbe38197348118b9abadc1857681fefa3bf4cb29` (2026-04-16) |
| code-cartographer (archive) | `majiayu000/claude-skill-registry-data`, `data/code-cartographer/` | `a21980a5b576646393ed574f158d7dd92fae4c3f` |
| code-cartographer (pointer) | `majiayu000/claude-skill-registry`, `skills/data/code-cartographer/` | `a79e894ce74217ac8e90676b99779ed537d779e6` |

Notes on sources:
- The playbook URL in `prior-art.md` (`/pages/tooling/claude-code`) now returns 404 `[web]`. The page moved to `/pages/reverse-engineering/tooling/claude-code/`, and it names the plugin repo `[repo]`.
- The registry entry for code-cartographer is now a pointer, not a skill. It links to an archived SKILL.md snapshot dated 2026-10-08 `[web]` `[repo]`.
- The archive's `metadata.json` names the original author's repo, `Jonely235/claude-skills`. That repo returns 404 now, so the archive is the only copy read. The metadata marks the licence as unknown and says "do not treat as MIT" `[repo]`. Borrow ideas, not text.

---

## 1. DEFRA `claude-legacy-reveng-plugin`

### What it is

A Claude Code plugin for DEFRA's Legacy Application Programme (LAP). It turns three kinds of input into a PRD for a **rewrite**, then splits the PRD into feature specs. Its target is a .NET/VB and SQL Server estate `[repo]`. It has 3 skills, 8 agents, an empty `hooks.json`, and a bash wrapper CLI called `reveng` `[repo]`. Its status is "Early development" `[repo]`.

### Inputs

| Directory | Contents | Source |
|---|---|---|
| `src/` | Legacy source (`.sln`, `.vbproj`, `.cs`, `.vb`, `.aspx`, `.sql`, `.rdl`, …) | `[repo]` |
| `screenshots/` | UI screenshots | `[repo]` |
| `transcripts/` | Stakeholder interview transcripts (`.txt`) | `[repo]` |

The playbook calls all three "mandatory": code gives "ground truth", screenshots give the UI, and transcripts give "domain context … that code alone cannot reveal" `[repo]`.

### Workflow

| Phase | Who | What happens | Human step | Source |
|---|---|---|---|---|
| 1. Gather inputs | People | Collect code, screenshots, interviews | Yes | `[repo]` |
| 2. Curate | `digital-content-curator` agent → `image-to-html` and `curate-transcript` skills | Each screenshot becomes unstyled semantic HTML with PII swapped for fakes. Each transcript is copied, then off-topic passages are deleted with Edit. Kept text is never rewritten. | No | `[repo]` |
| 3. Review curated outputs | BA or user researcher | Check mockups and transcripts for fidelity, PII, and accidental removals. Re-run the skill on bad files. | **Gate** | `[repo]` |
| 4. Analyse and synthesise | `product-manager` agent | Runs four analysts (two code, two content), then writes `PRD.md` | No | `[repo]` |
| 5. PRD review and sign-off | Team and product owner | Check completeness, accuracy, hallucinations, open questions, domain language | **Gate** | `[repo]` |
| 6. Decompose | `prd-to-features` agent → N parallel `feature-writer` agents | Plans features in build layers, **waits for the user to confirm the plan**, then writes one file per feature | **Gate** | `[repo]` |

After this, the separate re-engineering phase (the `ralph` loop runner) builds the new system from the feature files `[repo]`.

### Agents and their read lanes

Each agent has a **hard read constraint**. It may only read its own inputs and must stay out of the others' topics `[repo]`.

| Agent | May read | Writes | Out of scope for it |
|---|---|---|---|
| `application-developer` | `src/` only | `output/application-analysis.md` | SQL internals, schema |
| `database-analyst` | `src/` only | `output/database-analysis.md` | Workflows, page flows, app-level rules |
| `business-analyst` | Curated transcripts and HTML mockups | `output/domain-analysis.md` | Code, screens, tactical DDD |
| `interaction-analyst` | Curated transcripts and HTML mockups | `output/interaction-analysis.md` | Code, DB, strategic DDD |
| `product-manager` | **Only** the four analysis files | `output/PRD.md` | Raw sources of any kind |
| `prd-to-features` | `PRD.md`, existing `FT-*.md` | Spawns writers | — |
| `feature-writer` | Only what its prompt contains (tool list: `Write`) | One `FT-XXX-slug.md` | — |

### Output documents

Committed deliverables are the four analyses, `PRD.md`, and `features/FT-*.md`. The HTML mockups and curated transcripts are intermediate and go in `.gitignore` `[repo]`.

```
output/
├── html/                    # intermediate, gitignored
├── transcripts/             # intermediate, gitignored
├── application-analysis.md
├── database-analysis.md
├── domain-analysis.md
├── interaction-analysis.md
├── PRD.md
└── features/FT-001-<slug>.md …
```

Every analysis file starts with an HTML comment listing **every input file read**, "to support provenance tracing" `[repo]`:

```markdown
<!-- Input files processed:
- src/MyApp/Web.config
- src/MyApp/Default.aspx.vb
-->
```

Sections of each document `[repo]`:

| Document | Sections (all mandatory unless noted) |
|---|---|
| `application-analysis.md` | 1 Overview (stack, solution structure, config) · 2 User roles and access · 3 Features and capabilities (per feature: description, pages, source files) · 4 Workflows (type, trigger, numbered steps with file refs, state transitions) · 5 Business rules (`BR-xxx`, Criticality, Source) · 6 Domain model (entities, enums, relationships) · 7 Integration points (type, endpoint, direction) · 8 Reports · 9 App-to-DB cross-reference (entity→table, proc calls) |
| `database-analysis.md` | 1 Schema (per table, indexes, lookup tables) · 2 FK/unique/check/default constraints · 3 Views · 4 Procs and functions (callers, or "Orphaned") · 5 Triggers · 6 DB-level business rules (`BR-xxx`) · 7 Cross-reference: proc status matched/orphaned/missing, inline SQL by file |
| `domain-analysis.md` | 1 Ubiquitous language (alphabetised, Source) · 2 Bounded contexts (each term in exactly one) · 3 Subdomains (core/supporting/generic) · 4 Context map (table plus Mermaid) · 5 Actors · 6 Domain rules (`DR-xxx`) |
| `interaction-analysis.md` | 1 Screen inventory · 2 User workflows (trigger, outcome, Mermaid flowchart, step table) plus Workarounds · 3 Screen navigation map · 4 Transcripts-to-screens cross-reference, flagging gaps both ways |
| `PRD.md` (sections optional, "include only what you have") | Overview · Actors · Domain model (contexts with Criticality, context map, entities) · Screens · Business rules · Workflows (`sequenceDiagram`) · Computed fields · Reports · Behaviour (Gherkin) · Roles · Security · External systems · API contracts · **Open questions** · **Known limitations** · Data migration · NFRs · Glossary · Sources |
| `FT-XXX-<slug>.md` (21 sections, all mandatory) | Metadata (upstream/downstream features, PRD reference, open-question count) · Problem · Benefit hypothesis · Personas · Goals · Scope · User stories (`US-xxx`, ASCII wireframes, Gherkin) · Flows · UI layout · Business rules · Data model · Integrations · NFRs · Legacy pain points · Internal deps · Business deps · Assumptions · KPIs · Effort · Open questions · Definition of Done · Glossary |

A workflow step row in `interaction-analysis.md` looks like this `[repo]`:

```markdown
| Step | Screen | User action | Key fields/controls | Business rules | Mockup reference | Transcript reference |
```

### How it finds things

- **Features and entry points.** `application-developer` reads the `.sln`, then project files, then `*.config` (connection strings, auth mode, endpoints), then globs every source type. It skips `*.designer.*` files and reads **every** remaining file: "Do not sample or skip files" `[repo]`. Features are "functional areas" named by the agent. There is no explicit entry-point catalogue (routes, handlers, jobs) `[inferred]`.
- **Data flows.** These come from cross-references, not tracing. `database-analyst` greps for inline SQL (`CommandText\s*=`, `"SELECT\s+`, …) and for procedure references. Then it matches calls to definitions and labels each one matched, orphaned or missing `[repo]`. `application-developer` maps entities to tables and procs to callers `[repo]`.
- **Business rules.** Rules come from four lanes with their own ID series: app `BR-xxx`, DB `BR-xxx` (the same prefix, so they collide `[inferred]`), domain `DR-xxx`, and PRD `BR-xxx`. The PRD reconciles them into one statement that cites all sources `[repo]`.
- **User view.** Screens come from screenshots turned into HTML, which is cheaper than images in context `[repo]`. Workflows come from transcripts and are matched to mockups. Unmatched items are flagged in both directions `[repo]`.
- **Feature boundaries for specs.** Boundaries come from bounded contexts, screens, workflows and rule clusters. Then the agent builds a dependency graph: data foundations go in layer 0, domain screens in the middle, and auth, navigation and dashboards last. "A screen that … aggregates other features is a consumer of those features" `[repo]`.

### Uncertainty, confidence and evidence

- **No confidence levels.** The only graded label is **Criticality** (Core, Supporting or Peripheral). It is based on how often an item is mentioned and whether it sits in a primary workflow. It measures importance, not certainty `[repo]`.
- **Evidence by citation.** Every table has a `Source` column with a file path. File paths only: no line numbers or symbols `[repo]`.
- **Refuse rather than guess.** "Do not speculate … say so rather than guessing." The business analyst goes further: "If a concept is ambiguous or inferred … leave it out" `[repo]`. So inferred knowledge is **dropped**, not labelled `[inferred]`.
- **Open Questions as the uncertainty sink.** Each entry states what was found, why it is ambiguous, and a direct question that would resolve it. Conflicts between code and DB on a field are documented both ways and raised as questions `[repo]`.
- **One inference label.** NFRs are tagged "inferred from code — verify with operational team" `[repo]`.
- **Known Limitations** are kept apart from requirements: broken features, workarounds, dead code, missing FKs. "Do not suggest fixes" `[repo]`.
- **Quality check.** The PM checks that each analysis has its expected headings and more than 20 lines, otherwise it logs a warning in Open Questions `[repo]`. `validate-mermaid` renders each diagram through an MCP tool and fixes it, with up to 2 retries `[repo]`.

### Scale

- **Lanes as subagents.** The two code analysts run in parallel with the two content analysts `[repo]`. (The `reveng` CLI plan runs them one after another in v0.1 `[repo]`.)
- **Context firewall.** The PM never reads raw sources, only the four analyses `[repo]`. Feature writers get verbatim PRD extracts plus the shared actors and glossary, "Do not summarise" `[repo]`.
- **Fan-out per file for curation.** One subagent per screenshot or transcript, "to keep images out of your context" `[repo]`.
- **Escape hatch.** With 50+ files the curator "may exhaust its turn budget". The fix is a bash loop with one `claude -p` per file that skips files already done, so it can resume `[repo]`.
- **No chunking for code.** The application analyst reads all of `src/` in one context. Nothing splits a large solution by project `[inferred]`. Cost guidance is "tens of dollars" for 20–40 screenshots, 2–3 transcripts and a medium codebase `[repo]`.

### Freshness

- The analysts and the PM "regenerate the output from scratch" on every run `[repo]`. That avoids drift between runs, but it means no diffs, no stable rule IDs across runs, and no way to keep human edits `[inferred]`.
- `prd-to-features` is the exception. It is **incremental**: it reads existing `FT-*.md` files, continues the FT and US numbering, and writes only uncovered features `[repo]`.
- The output is a one-time snapshot for a rewrite: "This marks the end of the reverse engineering phase" `[repo]`. There is no drift hook and no maintain loop. `hooks.json` is empty `[repo]`.

### Weaknesses

- Tied to one stack (.NET/VB, SQL Server). The prerequisite checks stop if no `.sln`/`.vbproj`/`.csproj` is found `[repo]`.
- It needs transcripts and screenshots. It cannot work on code alone, and the PM stops without curated content `[repo]`. That fails our "nobody to ask" case `[inferred]`.
- "Read every file" in one context does not scale `[inferred]`.
- Inferred knowledge is thrown away instead of being kept with a low-confidence label `[inferred]`.
- No call-order or API-sequence view for consumers. Workflows are screen flows and sequence diagrams `[repo]`.
- No live verification. "Hallucination detection" is a manual review step `[repo]`.
- Template slips: the PRD has two sections numbered 9, and `BR-xxx` is reused across app and DB files `[repo]`. The 21-section feature template asks for KPIs and effort estimates that the source cannot back up `[inferred]`.

---

## 2. code-cartographer

### What it is

A single 159-line SKILL.md. It has no references, scripts or templates. It runs on demand for **one target** (a function name or a file path). It writes nothing to disk: the answer goes back in chat `[repo]`.

### Workflow `[repo]`

1. **Locate the target** with Glob, then Grep (`function name|^name\s*[:=]|def name`).
2. **Trace callers.** Grep the name across the repo, excluding `node_modules`, `vendor` and `dist`. Go at most 5 levels up.
3. **Trace callees.** List calls in the body, imports and instantiations. Recurse at most 3 levels down. Stop at the standard library, framework methods and third-party code.
4. **Detect side effects** in the target and its direct dependencies:
   - global state: globals, singletons, statics
   - external I/O: DB/ORM calls, HTTP, filesystem, env vars
   - hidden behaviour: listeners and pub/sub, timers, logging, exceptions that bubble up
5. **Filter noise.** Leave out vendor, build output, generated files and tests (unless coverage is the question). Focus on `src/`, `lib/`, `app/`.
6. **Output three things:**
   - A Mermaid `graph TD` with edges labelled `calls`, `uses`, `writes` and `reads`. External systems are red (`#ff9999`), global state and side effects orange (`#ffcc99`), pure logic plain.
   - A **"Don't Touch" list.** A file goes on it if it is called by 5+ files, has critical side effects (schema, auth, payments), or has no tests and changes sensitive state. Each entry has a one-line reason, e.g. `src/auth/permissions.js - Modifies user roles, referenced by 12 files, no tests`.
   - A **two-sentence summary**: what it does, and its main risks or side effects.

Triggers include "I need to refactor this but I'm scared to break things" and "Who depends on this file?" `[repo]`.

### Against our checklist

| Topic | What it does | Source |
|---|---|---|
| Finding features and entry points | Not covered. The user names the target. | `[repo]` |
| Data flow | Calls and reads/writes in one diagram, bounded by depth | `[repo]` |
| Business rules | Not covered | `[repo]` |
| Confidence and evidence | None. No citations, no confidence, no "unknown" | `[repo]` |
| Human in the loop | Only the user's question | `[repo]` |
| Scale | Depth limits and framework/library stop rules. No subagents. | `[repo]` |
| Freshness | Not covered. Nothing is saved. | `[repo]` |

### Weaknesses

- It matches by name with grep. It will miss dynamic dispatch, DI, reflection and routes declared in config. It will also give false hits when names collide `[inferred]`.
- It excludes tests by default, yet uses "no tests" as a Don't Touch criterion, so it cannot check that criterion as written `[inferred]`.
- Its side-effect scan covers only the target and its **direct** dependencies, while callees are traced 3 levels down `[repo]`.
- Its thresholds (5+ callers, 5 up, 3 down) are fixed, with no stated basis `[repo]`.
- Unknown licence, and the upstream repo is gone `[repo]`.

---

## 3. Side by side

| | DEFRA plugin | code-cartographer |
|---|---|---|
| Unit of work | Whole application | One function or file |
| Output | 4 analyses + PRD + feature specs on disk | Chat answer: diagram, risk list, 2 sentences |
| Purpose | Requirements for a rewrite | Safe local change |
| Discovery | Read everything, cross-reference lanes | Grep callers and callees with depth limits |
| Evidence | File path in every row, input manifest per file | None |
| Uncertainty | Open Questions; inferred items dropped | None |
| Human gates | 3 (curation review, PRD sign-off, feature plan) | None |
| Scale | Lane subagents, per-file fan-out, resumable loop | Depth limits |
| Freshness | Regenerate from scratch; specs incremental | Not covered |

---

## Borrow

1. **Read lanes with hard scope rules.** Separate agents for code, data store, user-facing surface and domain language, each told what it may read and what belongs to another lane. The synthesiser reads only lane outputs. This gives clean context and clear ownership. *[discover skill]*
2. **Input manifest per generated file.** Each map file records what it was built from. Add a commit SHA and file hashes so we can detect staleness, which DEFRA does not. *[evidence model, freshness]*
3. **Source column on every table row.** Use `path:line` or `path#symbol` rather than a bare file path. *[format spec]*
4. **Cross-reference status vocabulary.** Matched, orphaned (defined but never called) and missing (called but not defined), for procs, endpoints, jobs and events. It is cheap and finds dead code and hidden dependencies. *[discover skill]*
5. **Unmatched-in-both-directions checks.** Screens with no workflow and workflows with no screen, generalised to features with no entry point and entry points with no feature. This also measures coverage. *[discover skill, completeness]*
6. **Open Questions format.** What was found, why it is ambiguous, and the direct question that resolves it. Q&A answers should close these and write back. *[Q&A skill]*
7. **Known Limitations kept apart from behaviour**, with "do not suggest fixes". This matches our split between actual and intended behaviour. *[format spec]*
8. **Upstream/downstream feature dependencies and build layers.** Aggregators (dashboards, navigation, auth shells) are consumers of the features they link to. This feeds "who consumes it" and the order of the index. *[index layout]*
9. **Mandatory sections with an explicit "none found because …" note**, so an empty section is not mistaken for a skipped one. *[format spec]*
10. **Per-file fan-out with skip-if-done resumability** for big inputs. *[scale]*
11. **Mermaid validation step** after writing any diagram. *[format spec]*
12. From code-cartographer: **the side-effect checklist** (globals, singletons, statics, DB, HTTP, filesystem, env, listeners, timers, exceptions). Use it as the effect sketch prompt. Also borrow **edge verbs** (`calls`, `reads`, `writes`, `uses`), **depth limits with framework stop rules**, the **"Don't Touch"/risk list with a one-line reason each**, and a **two-sentence summary** at the top of every deep dive. *[feature templates]*

## Avoid

1. **Requiring transcripts or screenshots.** featureMap must work from code alone. Human inputs only raise confidence.
2. **Dropping inferred knowledge.** Keep it with a low-confidence label and evidence, rather than leaving it out ("leave it out" loses signal on legacy code).
3. **Regenerating everything from scratch every run.** It breaks stable IDs, diffs and human edits. Update incrementally, as `prd-to-features` does.
4. **One context reading the whole source tree.** Chunk by feature or module with subagents.
5. **Duplicate ID series across lanes** (`BR-xxx` in two files). Use one namespace, or feature-scoped IDs.
6. **Criticality standing in for confidence.** Keep importance and certainty as separate fields.
7. **Speculative template sections** (KPIs, effort, benefit hypothesis). They are not derivable from code.
8. **Stack-specific prerequisite checks** that stop the run.
9. **Grep-by-name as the only call tracing** (code-cartographer). Note dynamic dispatch, DI and config routes as known blind spots, and lower confidence there.
10. **Ephemeral output** (code-cartographer). Every answer should land in the map.

## Open questions for featureMap

Mostly for fm-xl0.1 (map directory layout).

1. **Lane files or feature files as the primary unit?** DEFRA writes system-wide lane files (application, database, domain, interaction) and derives features afterwards. pstack and we lean toward one file per feature. Do we also keep system-wide files under `docs/feature-map/` (for example `system/data-model.md`, `system/integrations.md`, `system/roles.md`, `glossary.md`) that features link to, so each fact has one home?
2. **Committed vs intermediate artefacts.** DEFRA gitignores regeneratable intermediates. Which featureMap outputs are intermediate (raw lane notes, curated inputs) and which are deliverables? Does the layout need a gitignored `work/` or `.cache/` folder?
3. **Where does provenance live?** In a manifest comment at the top of each file (DEFRA), in front matter, or in one `manifest.json` per map with commit SHAs and hashes for drift checks?
4. **ID scheme.** Globally sequential `FT-001` (DEFRA) or stable slugs? Sequential IDs survive renames but not reordering. Slugs read better. How are rule and open-question IDs scoped?
5. **Where do human-supplied inputs go** (interview notes, screenshots, Q&A answers), if we accept them at all? Inside `docs/feature-map/`, or a sibling folder?
6. **Is the risk register ("Don't Touch", pinch points, coupling hot spots) one top-level file** or a section of each feature?
7. **Does the index carry the dependency graph and build layers** (DEFRA's plan table), or does that go in a separate `dependencies.md`?
8. **Where do open questions live:** per feature, in one top-level `open-questions.md`, or both with an index?
9. **Cross-reference reports** (orphaned or missing endpoints and procs, features without entry points): a standing `coverage.md` in the map, or output of a check command only?
