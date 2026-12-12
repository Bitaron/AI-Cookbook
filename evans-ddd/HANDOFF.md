# evans-ddd: implementation handoff

Status as of 2026-12-12: **built, v0.1.0.** `claude plugin validate evans-ddd` passes; its only warning is that there is no icon. Dry runs used headless `claude -p --plugin-dir` sessions that accepted every recommendation. They needed `--add-dir` on the plugin and upstream folders, because otherwise headless mode refuses to read the disclosed files.
- **A (library, books and e-books; 6 rounds):** every round used `grilling`'s format. Round 1 asked core vs generic: Lending is core, Catalogue, Identity and Notifications are generic. Glossaries were written for 5 contexts. `GLOSSARY-MAP.md` lists 8 contexts, each with a class tag, and every relationship names a pattern and direction. Whirlpool scenarios ran on core decisions in rounds 2 and 3, and round 4 hit a breakthrough (the new state Allocated, and Checked In). `src/lending/MODEL.md` first appeared in round 4, after the round-3 aggregates settled. Three ADRs were written.
- **B (user login; 2 rounds):** login was classified generic in round 1, and "buy, borrow or build?" was asked in round 2. There were no aggregate questions and no `MODEL.md`.
- **Fixes the dry runs prompted:** generic contexts now ask buy/borrow/build in the round right after they are classified, with a conditional recommendation when it depends on an unknown fact. Each relationship line names exactly one pattern. `MODEL-FORMAT.md` allows an optional `States` line and a `## Policies` section.
- **Upstream:** checksums of all 1824 files in the marketplace cache are the same before and after. The cache is not a git repo, so `git status` could not be used.
- **Licences:** the DDD Crew repos' licence files are CC BY-SA 4.0. The README bodies say CC BY 4.0, so the stricter licence is credited and their text is paraphrased. The whirlpool diagram is CC BY-SA and is paraphrased too.

This file was the brief for the agent who built it. Build everything inside this folder (`evans-ddd/`). Don't touch anything outside it except the one-row table update in the repo's root `README.md`.

Before writing any skill file, call the Skill tool with `writing-for-agents`. It is the house style for skills: leading words, steps with completion criteria, progressive disclosure, no restating what upstream already says.

## Goal

Grill the user in the style of Eric Evans's *Domain-Driven Design*: the ubiquitous language, bounded contexts and context maps, core vs supporting vs generic subdomains, aggregates, and above all **iterative** modelling (knowledge crunching, the model exploration whirlpool, refactoring toward deeper insight). Do this **on top of** Matt Pocock's skills without changing what they intend.

## Decisions already made (don't reopen these)

| # | Decision | Why |
|---|---|---|
| D1 | **Don't edit or fork** Matt Pocock's `grilling`, `domain-modeling` or `grill-with-docs`. Add new skills that compose with them. | They live in a marketplace plugin that updates and would overwrite edits. `grilling` is also shared by wayfinder, triage, grill-me and surveyor, so DDD content inside it would leak everywhere. |
| D2 | A separate plugin in this repo, `evans-ddd/`, next to `learn/` and `hostwright/`. | Works on its own and from surveyor (on the `wayfinder` branch) alike. |
| D3 | `GLOSSARY.md` stays **language only**, as upstream requires. Tactical model notes go in a per-context `MODEL.md` that opens with a short agent card. | Upstream: "GLOSSARY.md should be totally devoid of implementation details." Aggregates and invariants need a home that isn't the glossary. |
| D4 | The whirlpool stress test (tell the scenario, then ask for the one that would break the model) runs **only on hard-to-reverse decisions and on core-domain questions**, not on every round. | The user's wider goal (see surveyor) is to cut human time per decision. |
| D5 | No Event Storming, Domain Storytelling or Example Mapping in v1. | Keeps v1 small; the anchor is Evans's patterns plus DDD Crew canvases. |
| D6 | Keep `grilling`'s interview format exactly: frontier rounds, numbered questions, a recommended answer for each, facts looked up by the agent, not the user. `evans-ddd` only supplies *what* to ask and *what to write*. | Keeps the original intent. |

## Read these first (upstream, installed version 1.3.1)

Base: `/home/bitaron/.claude/plugins/cache/mattpocock/mattpocock-skills/1.3.1/skills/`

- `productivity/grilling/SKILL.md`: interview mechanics. Compose with it; don't copy it.
- `engineering/domain-modeling/SKILL.md`, `GLOSSARY-FORMAT.md`, `ADR-FORMAT.md`: glossary, `GLOSSARY-MAP.md` and ADR rules. `evans-ddd` extends these formats and never redefines them.
- `engineering/grill-with-docs/SKILL.md`: the one-line wrapper to mirror.
- `productivity/writing-for-agents/SKILL.md` and `SKILL-MECHANICS.md`: how to write the skills.

External sources (fetch when writing the reference files):

- Evans, *DDD Reference* (CC BY 4.0, may be quoted with attribution): https://www.domainlanguage.com/ddd/reference/ (PDF: https://www.domainlanguage.com/wp-content/uploads/2016/05/DDD_Reference_2015-03.pdf)
- Evans, Model Exploration Whirlpool: https://www.domainlanguage.com/ddd/whirlpool/. Read the diagram/PDF for the exact steps; the loop below is from memory and must be checked against it.
- DDD Crew canvases (**CC BY-SA 4.0**, so **paraphrase**, never copy text, and credit them): https://github.com/ddd-crew/bounded-context-canvas, https://github.com/ddd-crew/aggregate-design-canvas, https://github.com/ddd-crew/context-mapping, https://github.com/ddd-crew/core-domain-charts
- Prior art worth a look, not copying: https://github.com/melodic-software/claude-code-plugins (`ubiquitous-language`: rejected synonyms, audit) and https://github.com/jed1978/ddd-architecture-coach (per-context rules card).

## Deliverables

```
evans-ddd/
├── .claude-plugin/plugin.json      # name, version 0.1.0, description (match learn/'s shape)
├── README.md                       # what it is, install, the two skills, attribution
├── HANDOFF.md                      # this file; update its Status line when done
└── skills/
    ├── evans-ddd/
    │   ├── SKILL.md                # model-invoked
    │   ├── STRATEGIC.md            # disclosed reference
    │   ├── CONTEXTS.md             # disclosed reference
    │   ├── TACTICAL.md             # disclosed reference
    │   ├── WHIRLPOOL.md            # disclosed reference
    │   └── MODEL-FORMAT.md         # disclosed reference
    └── grill-with-ddd/
        └── SKILL.md                # user-invoked wrapper
```

Also add an `evans-ddd` row to the table in the repo root `README.md`.

### `skills/grill-with-ddd/SKILL.md`

Mirror `grill-with-docs` exactly, adding the third skill:

```markdown
---
name: grill-with-ddd
description: A relentless interview to sharpen a design in Eric Evans's domain-driven design, writing the glossary, context map, model notes and ADRs as we go.
disable-model-invocation: true
---

Call the Skill tool three times, for "grilling", "domain-modeling" and "evans-ddd".
```

### `skills/evans-ddd/SKILL.md` (model-invoked)

It must be **model-invoked** (no `disable-model-invocation`) so that `grill-with-ddd`, wayfinder's grilling tickets and surveyor can all reach it. Keep the description short and trigger-led, roughly: *"Evans-style domain-driven design questions and model notes: bounded contexts, context maps, core vs generic subdomains, aggregates, and iterating the model against scenarios. Use alongside grilling and domain-modeling when designing a domain."*

The body is short. It holds the steps every run needs; each level's material lives in its disclosed file:

1. **Place the question.** For the current topic, decide which level the frontier sits at: **strategic** (what is core?), **contexts** (where are the boundaries, and how do contexts relate?) or **tactical** (what is the consistency boundary?). Load only that level's file. Work top-down: tactical questions belong only to a context that is already settled **and** classified core. Done when every frontier question is tagged with a level.
2. **Feed the frontier.** Turn the level's checklist into `grilling` questions, each with a recommended answer. Look facts up in the code first. Done when the round is handed to `grilling` (this skill never runs its own interview format).
3. **Write as it settles.** Terms go to `GLOSSARY.md` (via `domain-modeling`'s rules). Context relationships go to `GLOSSARY-MAP.md` with a named pattern. Tactical notes go to `<context>/MODEL.md` (see `MODEL-FORMAT.md`). ADRs follow upstream's three-part test unchanged. Create files lazily. Done when nothing settled this round exists only in chat.
4. **Whirlpool, when it earns it** (D4). For a hard-to-reverse decision, or any question in a core context, load `WHIRLPOOL.md` and run the stress test before the decision counts as settled.

### `STRATEGIC.md`

- **Domain vision statement:** one short paragraph on what the core gives and why it matters. Offer to write it at the top of `GLOSSARY-MAP.md` (or `GLOSSARY.md` for a single context). Ask for it only once per repo.
- **Subdomain classification:** core, supporting or generic. Ask what differentiates the business, what could be bought or replaced by a library, and what is necessary but not distinctive. Paraphrase core-domain-charts: differentiation vs complexity. Record the class on each context in `GLOSSARY-MAP.md`.
- **Depth rule** (a leading word: *depth*): spend grilling depth on core, run supporting at medium depth, and ask generic only "buy, borrow or build?".
- **Highlighted core / segregated core:** when the core is tangled with generic parts, ask whether to separate it.

### `CONTEXTS.md`

- Bounded context questions, paraphrased from the Bounded Context Canvas: name, purpose, strategic class, domain roles, inbound and outbound messages (commands, events, queries), the language it owns, business decisions it makes, assumptions, open questions.
- **Boundary signals:** the same word means different things → two contexts; a different team or a different rate of change → probably a boundary.
- **Context map:** for each relationship, name **one** of Partnership, Shared Kernel, Customer/Supplier, Conformist, Anticorruption Layer, Open Host Service, Published Language, Separate Ways or Big Ball of Mud. Quote Evans's one-line definitions from the *DDD Reference* (CC BY 4.0) with attribution. Give the upstream/downstream direction.
- **Extending `GLOSSARY-MAP.md`:** keep upstream's `## Contexts` and `## Relationships` sections and add the pattern and direction to each relationship line, e.g. `- **Ordering → Billing** (Customer/Supplier; Billing downstream): Ordering emits OrderPlaced…`. Add a class tag to each context line, e.g. `(core)`. Don't add new sections beyond the optional vision statement.

### `TACTICAL.md`

Use only for settled core contexts. Questions are paraphrased from the Aggregate Design Canvas plus Evans's building blocks:

- **Entity vs Value Object:** does identity matter, or only the attributes? Can it be immutable and replaced whole?
- **Aggregate:** which invariant must be true *immediately* after every command? Whatever must change atomically with it is the boundary; everything else references it by id and is eventually consistent. Ask about state transitions, commands handled, events emitted, and expected size and contention.
- **Domain Events:** what happened that the business cares about, named in the past tense in the ubiquitous language.
- **Domain Service:** an operation that belongs to no entity.
- **Repository / Factory:** only if the user is at code level; don't push it.
- **Supple design hints:** intention-revealing names, side-effect-free functions and assertions, raised only when reviewing existing code against the model.

### `WHIRLPOOL.md`

Evans's loop, adapted for a grilling round. **Check the steps against the whirlpool PDF before writing.**

1. **Harvest a scenario:** a concrete, specific story in the domain's words (names, amounts, dates), taken from the user or the code. If there is none, propose one and ask whether it is realistic.
2. **Tell it through the model:** narrate the scenario using only glossary terms and the current context, aggregate and event names. Every step that needs a word not in the glossary is a gap in the model.
3. **Code probe (optional):** if code exists, check that it can tell the same story. A mismatch is a finding to surface, as `domain-modeling` already does.
4. **Challenge:** propose the scenario most likely to break the model (an edge case, concurrency, a time boundary, a cross-context case) and ask it as the next grilling question.
5. **Refactor toward deeper insight:** when a scenario breaks the model, that is a *breakthrough*, not a failure. Propose the new model. Mark replaced terms as superseded (see below). Offer an ADR if upstream's three-part test passes.

Done when the model tells the challenge scenario without new words, or the break is recorded and the new model is proposed.

**Superseded terms:** an extension of the upstream glossary format. Add one line under a term: `_Superseded_: <old term> (since <date or ADR>)`. Coding agents then use the new term in new code and propose renames for the old one. Keep upstream's `_Avoid_` line as it is; superseded is the history, avoid is the style rule.

### `MODEL-FORMAT.md`

`<context dir>/MODEL.md` sits next to that context's `GLOSSARY.md` (repo root for a single context). Create it lazily, the first time a tactical decision settles.

```markdown
# {Context} model

## Agent card
<≤15 lines: aggregates and the invariant each guards, events emitted, what other contexts may and may not touch. This is the part a coding agent loads.>

## Aggregates
### {Aggregate}
- **Invariant:** …
- **Commands:** …
- **Events:** …
- **Holds by id:** …

## Value objects
- **{Name}:** …
```

Rules: use glossary terms only (anything new goes to the glossary first). No file paths, no code except a type or state machine a prototype has already settled. Keep it short; the rationale belongs in ADRs.

## Acceptance check

Before calling it done:

1. `claude plugin validate evans-ddd` passes, and both skills load.
2. **Dry run A, small domain:** in a scratch repo (in `$CLAUDE_JOB_DIR/tmp` or similar, not this repo), run `/grill-with-ddd` on "a library lending books and e-books". Check that:
   - the rounds use `grilling`'s format;
   - a core/generic question appears early;
   - `GLOSSARY.md` gets terms;
   - contexts appear in `GLOSSARY-MAP.md` with patterns;
   - a whirlpool challenge fires on a core decision;
   - `MODEL.md` appears only once a core aggregate settles.
3. **Dry run B, a generic area:** ask about "user login". Check that it gets the shallow "buy, borrow or build?" treatment and no aggregate questions.
4. Confirm that upstream files are unchanged (`git status` in the marketplace cache shows nothing).
5. README credits Evans's *DDD Reference* (CC BY 4.0) and DDD Crew (CC BY-SA 4.0, paraphrased).

Record the dry-run results in this file's Status line, then commit on a branch (not `main`) and push.

## Out of scope / follow-ups

- **Surveyor integration** (on the `wayfinder` branch, `surveyor/README.md`): the floor **Intake** step should rerun the whirlpool against what the build taught, updating the glossary, context map and `MODEL.md` and marking superseded terms. Surveyor's decision tickets should name `evans-ddd` in their Notes. That is a separate change on that branch.
- An `audit` action that searches code for `_Avoid_` and `_Superseded_` terms (idea from melodic-software).
- Event Storming, Domain Storytelling and Example Mapping (D5).
