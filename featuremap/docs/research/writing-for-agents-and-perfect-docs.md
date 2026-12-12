# Research: `writing-for-agents` and `perfect-docs`

How two of mattpocock's skills shape featureMap. Researched 2026-12-12.

Source: the local snapshot of `mattpocock/skills` at commit `1fffdf0` (2026-12-09). Every path below is relative to that repo. All files were read in full.

| Skill | Files | Status |
|---|---|---|
| `writing-for-agents` | `skills/productivity/writing-for-agents/SKILL.md`, `SKILL-MECHANICS.md`, `agents/openai.yaml`; `docs/productivity/writing-for-agents.md`; `.out-of-scope/lazy-load-writing-for-agents.md` | Released. Renamed from `writing-great-skills` in v1.1 (`CHANGELOG.md`, #763). |
| `perfect-docs` | `skills/in-progress/perfect-docs/SKILL.md`, `learn.md`, `guides.md`, `reference.md`, `examples.md`, `links.md`, `style.md`, `agents/openai.yaml`; `.changeset/perfect-docs-skill.md`, `.changeset/perfect-docs-quick-start.md` | In progress, model-invoked, not yet released. |

Other files that mention them only point at them: `README.md`, `skills/productivity/README.md`, `skills/in-progress/README.md`, `.claude-plugin/plugin.json`, `skills/engineering/retro/SKILL.md`, `skills/engineering/ask-matt/SKILL.md`, `docs/engineering/retro.md`, `docs/engineering/ask-matt.md`. They add two facts. `retro` loads `writing-for-agents` in step 1 and uses it as the yardstick for judging steering files, not only for writing them (`.out-of-scope/lazy-load-writing-for-agents.md`). And the Codex `agents/openai.yaml` must not set `allow_implicit_invocation: false`, or the description can no longer trigger the skill (`CHANGELOG.md`, #766).

---

## 1. `writing-for-agents`

Its claim: a skill, an `AGENTS.md` and a doc reached by a pointer are written the same way. The goal is that the agent takes the same *process* every run, not that it produces the same output. The default fix is to delete, not to explain (`docs/productivity/writing-for-agents.md`).

### Core ideas

| Idea | What it says | Source |
|---|---|---|
| Context pointer | A line in context that names out-of-context material and the condition for reaching it. A skill description is one. Its *wording*, not its target, decides when and how reliably the agent reaches the material. | `SKILL.md` |
| Pointer rules | Front-load the leading word. One trigger per branch: synonyms for one branch count as one. Cut identity the body already carries. A must-have target behind a weak pointer is a variance bug: sharpen the wording before you inline the material. | `SKILL.md` |
| The two loads | **Context load**: always-loaded text costs tokens and attention every turn. **Cognitive load**: the human must remember which documents exist. Cognitive load is the price of human agency, so spend it where human judgement matters. | `SKILL.md` |
| Information hierarchy | Three rungs: in-file step, in-file reference, disclosed reference behind a pointer. Push too little down and the top bloats. Push too much and you hide what the agent needs. | `SKILL.md` |
| Progressive disclosure | The branching test: inline what every branch needs, and disclose what only some branches reach. Reference that buries steps makes following them a coin flip. | `SKILL.md` |
| Co-location | Keep a concept's definition, rules and caveats under one heading. Scattering is a different fault from duplication. | `SKILL.md` |
| Sprawl | A document too long even when every line is live. The cure is disclosure and splitting. | `SKILL.md` |
| Completion criterion | Every step ends on one. **Clarity**: can the agent tell done from not done? A vague bound invites premature completion. **Demand**: "every X accounted for" drives legwork. The best criteria are checkable and exhaustive. | `SKILL.md` |
| Premature completion | Visible later steps pull the agent to finish early. Sharpen the bound first. Hide later steps only if the rush is observed, and only across a real context boundary (a subagent or hand-off). | `SKILL.md` |
| Splitting | By sequence: when later steps tempt the agent to rush. By invocation: when a distinct trigger word or another skill needs its own reach. Each split costs a load. | `SKILL.md`, `SKILL-MECHANICS.md` |
| Leading word | A pretrained concept repeated as a token (*tight*, *red*, *tracer bullet*). It anchors behaviour in the body and triggers invocation in the pointer. Prefer an existing word to a coined one. | `SKILL.md` |
| Negation | Prohibitions make the banned behaviour more available. State the positive target. Keep a ban only as a hard guardrail, paired with the positive. | `SKILL.md` |
| Single source of truth | Each meaning lives in one place. Duplication costs tokens and inflates a meaning's rank. | `SKILL.md` |
| Environment as source | `package.json`, config, the directory tree and `--help` are sources of truth. A document that restates them is a **cache**. Cache only what the agent cannot find by looking: unwritten conventions, reasons, gotchas. | `SKILL.md` |
| Relevance and sediment | Check every line still bears on the task. Without pruning, stale layers settle because adding feels safe and removing feels risky. | `SKILL.md` |
| No-op | A sentence the model already obeys by default. Test: does it change behaviour? Delete whole sentences, not words. Settle disputes by running the document. A leading word too weak to beat the default is a no-op too: use a stronger word. | `SKILL.md` |
| Over-fit skill | A skill written up from one run fits that run. Keep the run as evidence, then strip what belonged to that repo and write for the class of task. | `docs/productivity/writing-for-agents.md` |
| Done | "It works, and you can no longer find duplication, sediment or no-ops." There is no automated eval. The document should get shorter as it gets better. | `docs/productivity/writing-for-agents.md` |

### Skill mechanics (`SKILL-MECHANICS.md`)

| Choice | Effect | How |
|---|---|---|
| Model-invoked | The agent and other skills can fire it. The human can still type its name. The description is permanent context load. | Omit `disable-model-invocation`. Write a model-facing description with the trigger branches. |
| User-invoked | Only the human can fire it. Zero context load, but the human is the index. | `disable-model-invocation: true`. The description becomes a one-line human summary with no trigger list. |

- Choose model-invocation only when the agent, or another skill, must reach the skill on its own.
- A model-invoked skill that is all reference can be the one home for reference that several skills share.
- Reference shared by two user-invoked skills can live in neither. Put it in a plain file outside the skill system that both point at.
- A **router skill** is one user-invoked skill that names the others and when to use each. It can hint, never fire.

### Shape of the skill itself

The SKILL.md is 81 lines, all reference. The description is 17 words: "Writing documents for agents. Use when creating or editing skills, or modifying AGENTS.md or CLAUDE.md." It names what the material is, then the branches. One pointer near the top discloses `SKILL-MECHANICS.md` for the skill-only branch. Terms are bolded once at their definition and never get a separate glossary (the old `GLOSSARY.md` was merged in so each term has one treatment, `CHANGELOG.md` #763).

---

## 2. `perfect-docs`

A target state for a library docs site, for any language and docs tool. "Measure a docs site against this target: every gap is a finding, and every change moves the site toward it." Each automated check says what it must guarantee; the project picks the tool (`skills/in-progress/perfect-docs/SKILL.md`).

### Vocabulary and sections

The skill fixes a vocabulary and says to use each word in one sense: Learn, Quick start, Mode, Guide, Reference, Concept, Learning graph, Forward mention, Home, Entry, Aside, Fold.

| Section | Owns | Links out to |
|---|---|---|
| Quick start (one per mode) | Shortest path from install to working, checked code. Teaches nothing. First in the navigation. | Learn for concepts, Reference for exports |
| Learn | What each concept is, why it exists, the order to learn it | Reference, on every export mention |
| Guides | The steps and choices of one task | Learn for concepts, Reference for exports |
| Reference | What each export does | Learn, for the concept behind it |

**One home per fact.** A fact lives in exactly one home. Every other page links there, with at most a one-line gloss. A change is then a one-place edit and the site cannot contradict itself.

**Completeness.** Every mode has a quick start, every concept has a home in Learn, and every public export has an entry in Reference. Guides are extra and never needed for completeness.

### Learn (`learn.md`)

- **Learning graph.** Concepts are nodes. An edge from A to B means B makes sense only after A. No cycles. Sketch it in working notes before writing; it is never committed or checked.
- **Forward mention** is a cycle: a concept used before its home. Order sections to remove them. One that survives every order is kept to a name and a link, and counted as a cost.
- **Order.** Group related concepts. Go broad first, deep later. Go deep early on a concept that unlocks most of the rest.
- **First section sells.** It names the problems the library solves. It is the only place that sells.
- **Problem-first arc** for every section: the problem (in the reader's words, with code that hurts without the concept, or a named gap) -> the concept, by its glossary term -> the concept working, as a concise example -> what it unlocks.
- **Asides** are collapsible blocks, closed by default, for depth a first-time reader can skip: leaves of the graph, edge cases.
- **Homes** are headings with stable anchors, not necessarily pages.

### Guides (`guides.md`)

- One task, titled the way a developer searches: "Add retries to a fetch call".
- Topics come from real questions: issues, discussions, chat, search terms. A topic found by walking the API belongs in Reference.
- Shape: the end result in one or two lines; what it assumes (links to Learn); steps, each an action plus its code; the complete checked result.
- A Guide explains no concept. It links to Learn and Reference instead.

### Reference (`reference.md`)

- One **entry** per public export. Its anchor is the export's name.
- An entry holds: the signature as a checked code block, what it does (parameters, return, errors), and at least one link to Learn. It describes; it does not teach.
- Written by hand, never generated from doc comments.
- Things with no export (config files, CLI flags, environment variables) get hand-written entries too, each with a coverage check against where its options are defined.

### Examples (`examples.md`)

- Concise: each shows the problem it solves and nothing else.
- **Folds** hide imports and setup instead of deleting them. The full example, folds included, is what gets checked.
- **The examples check.** Every code block is checked in CI by the project's compiler or type checker against current source, either extracted in place or included as a region of a real, already-tested file. Checking is required; running is a bonus. Blocks that are not code (shell, output, pseudo-code) carry an explicit mark.

### Links (`links.md`)

- Every export mention in Learn and Guides links to its entry, every mention, not only the first. Every concept a Guide relies on links to Learn. Every entry links to Learn.
- Every internal link and anchor resolves.
- The repo commits a URL list of every page and anchor. The build regenerates it, so a rename shows as a diff. A page that leaves the list needs a redirect; an anchor needs an alias on its new heading; a deleted item redirects to its nearest parent. Redirects stay for good.

### Automated checks and the style review

| Check | Fails the build when |
|---|---|
| Examples | A code block does not compile or type-check against current source |
| Coverage | An export has no entry, or an entry names no export (both ways) |
| Cross-links | An export mention is unlinked, or an entry has no Learn link |
| Links | A link or anchor does not resolve |
| Redirects | A page or anchor left the URL list with no redirect or alias |

What no check can judge goes to the **style review** (`style.md`): an agent reviews every changed page and names the line and the rule for each finding. It looks for a sentence that hedges or holds two ideas, a term used outside its glossary sense or a synonym for a glossary term, a fact restated where it should link, and a section that skips the problem or keeps a removable forward mention.

**Style.** Simple declarative English, one idea per sentence, stated as fact. Terms come from the repo's `GLOSSARY.md`, spelled and cased exactly. Learn draws on the glossary without mapping to it one to one.

---

## 3. What this means for featureMap

Each point is a design input. The beads issue it feeds is in brackets.

1. **The map is a cache of the code, so cache only what is expensive to find.** `writing-for-agents` calls a document that restates the environment a cache. The agent layer should not restate signatures, file lists or config an agent finds with one grep. It should hold call order, data dependencies, consumers, reasons, gotchas and divergences: what looking cannot reveal. This also limits drift: fewer cached facts, fewer stale ones. *[format spec, agent layer]*
2. **Pick invocation per skill, and put shared format reference in one home.** `featuremap-update` and `featuremap-ask` must fire without the user typing a name, so they are model-invoked. `featuremap-discover` runs once by hand, so it can be user-invoked with zero context load. `featuremap-maintain` depends on whether a hook or another skill fires it. The map format is needed by all four. Per `SKILL-MECHANICS.md`, it cannot live inside a user-invoked skill; put it in one plain reference file that every skill points at. *[skill layout]*
3. **Descriptions are pointers with branches.** Each model-invoked description states what the skill is, then one trigger per distinct branch, led by a word the user actually says ("feature", "how do I", "what calls"). Shared vocabulary across prompts, the map and the code makes triggering more reliable. *[all four skills]*
4. **Disclose by branch.** The discover skill has branches (web app, API, CLI, library; live verify available or not). Steps every run takes stay inline; per-branch reference goes behind pointers. This mirrors `perfect-docs`' topic files. *[discover skill]*
5. **Completion criteria should be exhaustive and checkable.** "Every entry point has a feature entry", "every claim has a confidence level", "every changed file is accounted for in some feature" beat "map the features". Discovery's "Is that all?" stopping rule from the books research is a good candidate. *[discover, update, maintain]*
6. **Use a subagent boundary where rushing is likely.** Hiding later steps only works across a real context boundary. Per-feature reader subagents (as in pstack) give each feature its own completion bar, free of the pull of "write the index". *[discover, maintain]*
7. **The manual layer maps onto perfect-docs' sections.**

   | perfect-docs | featureMap manual layer |
   |---|---|
   | Quick start per mode | One per way in: end user (UI), API consumer, operator or CLI |
   | Learn, concepts in learning-graph order | An overview that teaches domain concepts and introduces features in dependency order, drawing terms from the glossary |
   | Guides, one searchable task | The user-POV "how do I…" sections of each feature, titled by task. featuremap-ask answers become Guide candidates, since topics should come from real questions |
   | Reference, one entry per export | One entry per entry point (route, endpoint, command, job), with the feature's call order and data |
   | Home | Each fact has one home: a term in the glossary, a concept in the overview, a feature's behaviour in its feature file. Others link |
   | Aside | The technical deep dive and edge cases, collapsible, so a user reading the manual keeps their place |
   | Coverage check | Every route, endpoint or command in the code has a feature entry, and every entry names a real one. This is maintain's core drift check |
   | Examples check | API call sequences and usage snippets are checked against the code, or included from tests. Live verify is the "running is a bonus" tier |
   | Links and URL list | Stable anchors per feature and entry point. A committed anchor list makes renames visible in review. featuremap-ask and other agents link into these anchors |
   | Style review | maintain runs an agent review for hedges, glossary drift, restated facts and forward mentions |

   *[manual layer format, maintain skill, ask skill]*
8. **Reference is written by hand, not generated.** perfect-docs rejects generating Reference from doc comments. featureMap entries are agent-written from reading and running the code, which matches: the map describes behaviour, not comments. *[format spec]*
9. **Glossary is the vocabulary source.** Both skills require one sense per term. The glossary (mattpocock `domain-modeling` style) is the home for terms; feature files use its exact spelling and casing. *[glossary]*

---

## Rules for featureMap skills

A checklist to run on each SKILL.md before it ships. Source in brackets.

- [ ] Decide model- or user-invoked first. Model-invoked only if the agent or another skill must reach it on its own. [`SKILL-MECHANICS.md`]
- [ ] Model-invoked: the description says what the skill is, then one trigger per distinct branch. No synonym lists. Leading word first. [`SKILL.md`, Context pointers]
- [ ] User-invoked: `disable-model-invocation: true`, and the description is a one-line human summary. [`SKILL-MECHANICS.md`]
- [ ] The description does not repeat identity the body already carries. [`SKILL.md`]
- [ ] Shared map-format reference lives in one plain file outside the skills, pointed at by all four. No copy in any SKILL.md. [`SKILL-MECHANICS.md`, `SKILL.md` Pruning]
- [ ] Steps every branch needs are inline. Reference only some branches need sits in a sibling file behind a pointer whose wording says when to read it. [`SKILL.md`, Information hierarchy]
- [ ] A concept's definition, rules and caveats sit under one heading. [`SKILL.md`, Co-location]
- [ ] Every step ends on a completion criterion that is checkable and, where it matters, exhaustive ("every X"). [`SKILL.md`, Steps and completion criteria]
- [ ] Where the agent may rush, split by sequence across a real context boundary (subagent or hand-off), not an inline call. [`SKILL.md`, When to split]
- [ ] Repeated ideas are collapsed into leading words, pretrained words first. [`SKILL.md`, Leading words]
- [ ] Behaviour is stated positively. Any prohibition is a hard guardrail paired with its positive target. [`SKILL.md`, Negation]
- [ ] Nothing restates what one lookup finds (file tree, `package.json`, `--help`). Only conventions, reasons and gotchas are cached. [`SKILL.md`, Pruning]
- [ ] No-op pass: every sentence is tested for "does this change behaviour versus the default?" Failing sentences are deleted whole. [`SKILL.md`, Pruning]
- [ ] No meaning appears twice, in any form. [`docs/productivity/writing-for-agents.md`, It's working if]
- [ ] Examples are generalised for the class of task, not the repo the skill was first run on (Admission Portal). [`docs/productivity/writing-for-agents.md`]
- [ ] The skill is tested by running it, and gets shorter after review. [`docs/productivity/writing-for-agents.md`]
- [ ] If shipped for Codex too, `agents/openai.yaml` does not disable implicit invocation for model-invoked skills. [`CHANGELOG.md`, #766]

## Rules for the manual layer

- **One home per fact.** Terms live in the glossary, cross-feature concepts in the overview, a feature's behaviour in its feature file, an entry point's call order in its entry. Everywhere else links, with at most a one-line gloss.
- **The index is the learning graph made linear.** Order the overview broad first, deep later, with unlocking concepts early. The first section is the only one that sells: what the system is for.
- **No forward mentions** without a name and a link. Maintain counts surviving ones.
- **A quick start for each way in** (UI user, API consumer, operator), each ending in a working, checked result.
- **Feature user-POV sections are Guides.** Titled by task, in the user's words. They link to concepts rather than explain them.
- **Entry-point entries are Reference.** One per route, endpoint, command or job, anchored by its name. Each has the signature or request shape, what it does and returns, its errors, and a link to its feature and concept.
- **The deep dive is an aside.** Collapsible and skippable by a first-time reader.
- **Every example is checked.** API sequences and snippets compile against current code or are included from tests. Non-code blocks are marked as such.
- **Coverage runs both ways.** Every entry point in the code has an entry; every entry names something that exists.
- **Links and anchors resolve, and anchors are stable.** A committed anchor list shows renames as a diff; moved anchors keep an alias.
- **Prose style.** Short declarative sentences, one idea each, glossary terms exactly as spelled. The style review flags hedges, synonyms, restated facts and skipped problems, naming the line and the rule.
- **Guide topics come from real questions.** featuremap-ask's questions are the source list for new Guides.

## Open questions

1. **Does a per-feature file break "one home per fact"?** perfect-docs splits by kind of fact (concept, task, export). featureMap groups all facts about a feature in one file. Is the feature file the home for everything about that feature, with sections playing the Learn, Guide and Reference roles? Or do entry points get their own Reference pages that feature files link to?
2. **Where does the agent layer sit on the ladder?** Is it a disclosed reference the agent reaches via a pointer in `AGENTS.md`/`CLAUDE.md`, and what wording makes that pointer fire reliably without costing context load every turn?
3. **What is our "compiler"?** perfect-docs checks examples with the project's type checker. For HTTP call sequences the analogue may be an OpenAPI or Arazzo check, a test include, or live verify. Which is required and which is a bonus?
4. **Is the learning graph committed?** perfect-docs keeps it in working notes. A feature map may want the feature dependency graph committed, since agents use it. That contradicts the source, so decide on purpose.
5. **How is `featuremap-maintain` invoked?** Hook, other skill, or by hand decides whether it pays context load.
6. **Do we need a router skill?** With two user-invoked skills, probably not. Revisit if the plugin grows.
7. **How does featuremap-ask write back without duplicating?** An answer must land in the fact's existing home, or create a new home and link, never restate. What is the rule when the right home is unclear?
8. **Description length limits.** Neither skill gives a number. Check the Claude Code skill docs for any hard limit before writing descriptions.
9. **perfect-docs is in progress** and may change. Re-read it before the manual-layer format is fixed.
