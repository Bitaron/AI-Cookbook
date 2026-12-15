# Assumption-card format

Ticket `sv-pqg.8`. An assumption card is how surveyor puts one decision in front of you. The agent has already read the code and the research, so the card proposes an answer, shows its evidence and says what it costs if it's wrong. You accept it or correct it. A round page holds at most ~5–7 cards and should take minutes to read, so every field has a length limit.

The [tracker adapter contract](tracker-adapter.md) already fixes where a card lives: the **question is the issue title**, the **reasoning is prose in the body**, and **everything else is a `surveyor` block** at the end of the body. This doc defines that block and the rules for writing a card.

## Which tickets become cards

| decision kind | what the page shows |
|---|---|
| `grilling` | a card with a recommendation |
| `prototype` | a card **without** a recommendation: the options are the prototype's variations, and only you pick one (the agent never picks the winning variation itself) |
| `research` | no card. A research ticket closes with a fact and its sources, and other cards cite it as evidence. Facts are the agent's job. |
| `task` | no card: it's work, not a decision |

## What a card shows

In reading order:

1. **Question:** one line, worded so that accepting means "yes" to the recommendation.
2. **Chips:** confidence, door (`load-bearing` for a one-way door), kind, and `tentative` when the agent has already decided it.
3. **Recommendation:** the options, with the recommended one marked. If there's no real alternative, the question alone is the proposal.
4. **Why:** at most three sentences on why this answer.
5. **Evidence:** cited files, research, prototypes, earlier decisions.
6. **If wrong:** what breaks, and how hard it is to undo.
7. **Unblocks:** the tickets waiting on this one. surveyor computes this from the map's `blocks` links and never stores it on the card.
8. **Missing** (Unclear cards only): the fact or preference that would settle it.
9. **Actions:** Accept, pick another option, write your own, or open the drawer (Diagram, Animation, Ask, Research).

## How it's stored

````markdown
<!-- issue title -->
Keep every tenant in shared tables, isolated by tenant id and Postgres row-level security?

<!-- issue body -->
Thousands of small tenants means one schema to migrate, not thousands. Row-level
security filters rows even when a query forgets its WHERE clause.

```surveyor
v: 1
floor: sv-11
door: one-way
confidence: Likely
options:
  - Shared tables + tenant_id + row-level security
  - One schema per tenant
  - One database per tenant
rec: 0
evidence:
  - research: sv-13
    says: Postgres RLS filters every query; app must connect as a non-owner role
  - file: src/db/schema.sql
    says: every table already has a tenant_id column
  - decision: sv-12
    says: year one is thousands of small tenants, not a few large ones
if_wrong: Every query that relies on RLS needs an explicit filter or a new isolation model.
undo: a data migration for every customer
```
````

Any prose under the block, such as the surveyor's comments after an answer, is not part of the card.

### Block fields

| field | required | value | limit |
|---|---|---|---|
| `v` | always | format version, `1` | |
| `floor` | always | the floor's id | |
| `door` | always | `one-way` or `two-way` | |
| `confidence` | always | `Confident`, `Likely` or `Unclear` (see below) | |
| `options` | when there are real alternatives | list of 2–4 options | each ≤ 80 characters |
| `rec` | when `options` is set, except on `prototype` cards | 0-based index into `options` | |
| `evidence` | always, except an Unclear card with nothing to cite | list of `{<kind>: <ref>, says: <claim>}` | at most 5 items, each `says` ≤ 20 words |
| `if_wrong` | always | what breaks if the recommendation is wrong | one sentence, ≤ 25 words |
| `undo` | always | how hard it is to undo, as a phrase: "a config change", "a weekend", "a rewrite" | ≤ 12 words |
| `missing` | when `confidence: Unclear` | what would settle it, phrased so you can answer it | one sentence |
| `prefilled_from` | when an earlier answer decided it | `decision: <id>` or `adr: <path>` | |
| `briefing` | optional | path to the ticket's briefing page (see below) | |
| `answer` | written by surveyor when the card is resolved | see [Answers](#answers) | |
| `blocks`, `parent` | only when the tracker lacks native links or parents | ids, as in the adapter contract | |

The title and the prose have limits too:

- **Question:** ≤ 100 characters, a single line ending in `?`. The recommendation is stated in the question, so answering "yes" accepts it: write *"Keep every tenant in shared tables…?"*, not *"How should we isolate tenants?"* The exception is a `prototype` card, which has no recommendation and asks *"Which variation…?"*
- **Why:** ≤ 3 sentences, ≤ 60 words. If the reasoning needs more, put it in the briefing.

Evidence kinds: `file` (a path, optionally `:<line>-<line>`), `research` (a research ticket id or a URL), `prototype` (a path or URL), `decision` (a decision ticket id), `adr` (a path) and `url`. Cards may cite file paths; build tickets may not (see the ready-for-agent check in the README).

`door` drives the `load-bearing` label: the adapter sets the label on every `one-way` card so trackers can query it. If the label and the block disagree, surveyor treats the block as correct, fixes the label, and reports the mismatch.

### Block syntax

The block is a small subset of YAML, so any YAML parser reads it, and surveyor's zero-dependency viewer parses it with a few lines of code:

- top-level `key: value` lines, where each value is one line;
- lists as `- item` lines indented two spaces under their key; flow lists such as `[sv-15, sv-16]` only for lists of ids;
- evidence items as one-level maps: `- <kind>: <ref>` followed by an indented `says:` line;
- a value that contains `: `, ` #`, or starts with `[`, `{`, `-`, `"` or `'` is written as a double-quoted JSON string;
- `#` starts a comment only after whitespace, and comments are ignored;
- no multi-line strings, anchors or nested lists.

A reader ignores fields it doesn't know, so later versions can add fields without bumping `v`. `v` changes only when an existing field changes meaning.

## Confidence

| level | meaning | who decides |
|---|---|---|
| **Confident** | the evidence settles it; the agent would be surprised to be wrong | the agent may decide a two-way door as `tentative` |
| **Likely** | the evidence points one way, but a reasonable person could pick another option | the agent may decide a two-way door as `tentative` |
| **Unclear** | it depends on a fact the agent can't find or a preference only you have; the card names it in `missing` | always you |

Confidence describes the evidence, not how much the decision matters: `door` covers that. When to mark a card tentative, and how tentative becomes locked, is decided in `sv-pqg.20`.

## Answers

When the card is resolved, surveyor closes the ticket with a one-line reason (the answer in words) and adds `answer` to the block:

```surveyor
answer: accepted            # or "option 2", or "custom"
decided_by: human           # or "agent" for a tentative card nobody corrected
```

A `custom` answer keeps your text in the close reason. `accepted` versus a correction is what "cards accepted versus corrected" in the metrics counts (`sv-pqg.22`).

## Briefing page (optional)

When a card needs more than its fields hold, such as a diagram, a step-by-step animation or a longer comparison, the agent writes a briefing and sets `briefing:` on the card. The card itself stays the same size: the briefing opens in the drawer. A briefing is a list of blocks (`text`, `diagram`, `animation`, `code`). It is a local file under `.surveyor/briefings/<ticket-id>.json` and never goes into the tracker. Its exact schema belongs to the briefing page ticket (`sv-pqg.14`).

## Structure outline (load-bearing floors)

A floor is **load-bearing** when it holds at least one `one-way` decision; the foundation always is. Its round pages open with a structure outline: the types, signatures and module boundaries that the floor's decisions imply. It reads faster than prose and steers the build tickets toward vertical slices.

- It is stored in the floor's body as a ` ```surveyor-outline ` fenced block, written in the project's language or in TypeScript-style pseudocode when there is no code yet.
- It is **100–200 lines at most**, with no function bodies.
- Every module and type carries a comment with the decisions it comes from (`// sv-14, sv-16`), so a superseded decision shows which part of the outline to revise.
- surveyor rewrites it at each reconcile. It belongs to the floor, not to a card.

## Checklist before a card is posted

The agent checks every card before it goes on a page, and fixes it rather than posting it:

- [ ] The question is one line, ≤ 100 characters, and saying "yes" accepts the recommendation (a prototype card asks which variation instead).
- [ ] `options` has 2–4 real alternatives or is left out; `rec` points at the option the question proposes; a prototype card has no `rec`.
- [ ] Every Confident or Likely card cites at least one piece of evidence, and each `says` is a claim, not a topic.
- [ ] `if_wrong` names a concrete breakage and `undo` names its cost; a `one-way` door has an `undo` that is more than "a config change".
- [ ] An Unclear card has `missing`, worded as something you can answer.
- [ ] The why is ≤ 3 sentences, and anything longer is in the briefing.
- [ ] If an earlier decision or ADR already answers it, the card carries `prefilled_from` and is decided as tentative, not asked again.

## Status

Written 2026-12-15. It follows the locked adapter contract (card as a block in the issue body). Everything else here is a two-way door, cheap to change while nothing reads the format yet: the field names, the length limits, the YAML subset, the `answer` fields and the briefing location.
