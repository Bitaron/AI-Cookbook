# surveyor

> **Status: design.** Nothing is implemented yet. This README is the proposal.

Plan an effort too big for one Claude Code session and turn it into **build tickets an agent can pick up**. surveyor does the analysis, the research and, where talk can't settle a question, the prototypes. You read and answer decisions on calm pages in a browser, not in the terminal.

The job is to remove the planning bottleneck: the human time each decision costs. Agents can now build faster than people can plan for them (Steve Yegge on Gas Town; Matt Pocock's reason for writing wayfinder). surveyor is judged by how few minutes of your attention it needs per locked decision, and by how rarely its tickets need rework.

surveyor is an upgraded take on Matt Pocock's **wayfinder** skill:
- Original skill: [mattpocock/skills › skills/engineering/wayfinder](https://github.com/mattpocock/skills/tree/main/skills/engineering/wayfinder)
- Its guide and FAQ: [aihero.dev/skills-wayfinder](https://aihero.dev/skills-wayfinder)
- How other tools and practitioners attack the same bottleneck: [docs/research/prior-art.md](docs/research/prior-art.md)

It keeps wayfinder's core ideas: a destination fixed first, a map of decision tickets, the fog of war, and the frontier. It also folds in the two steps wayfinder hands off to, `to-spec` and `to-tickets`, so a cleared floor ends as linked build tickets, not a pile of decisions waiting to be collapsed.

## Size first

Not every effort needs a map. About 40% of tasks need no planning at all (Dex Horthy, HumanLayer). surveyor starts by sizing the work:

| Size | What surveyor does |
|---|---|
| **Small:** the way is clear and it fits one session | Implements it directly. No map, no tickets. |
| **Medium:** a few open questions, one session of planning | One round of assumption cards, then build tickets. No floors. |
| **Large:** foggy, more than one session | A full map: foundation, then floor by floor. |

surveyor never blocks edits to product code. When the work is small, building it *is* the plan.

## What changes from wayfinder

| Pain with wayfinder | surveyor |
|---|---|
| Every question costs a full answer, and "every question is three paragraphs long" (wayfinder FAQ). | **Assumption cards.** The agent reads the code and research and proposes each decision with its evidence, what goes wrong if it's wrong, and a confidence level. You approve the page and correct only the cards you disagree with. GSD reports ~2–4 corrections instead of ~15–20 questions with this pattern. |
| Long explanations are hard to read in a terminal; diagrams are limited and there's no animation. | **Pages in the browser.** Each round, the map, outline, spec, build tickets and intake is a page you read and answer in place. Any ticket opens a drawer with Diagram, Animation, Ask and Research. The terminal shows two lines per step. Cost appears only in a separate *Judge* view, used to decide whether surveyor is worth it. Prototype: [prototypes/surveyor-app](prototypes/surveyor-app/README.md). |
| Working one ticket per session is slow. | **Sweep rounds.** Claude briefs the frontier in parallel and you answer one page of at most ~5–7 cards, then one pass reconciles: it catches conflicts, rewrites tickets the answers made moot, and opens the next round. |
| A deep dive either needs a new session or buries the original question and wastes tokens. | **Dives.** A side session loads only that ticket and the decisions it depends on (to a set depth), then writes a short summary back. The main session reads only the summary. |
| The whole project is one huge, foggy map. Charting 27 tickets up front goes stale (wayfinder FAQ). | **Floors.** Foundation first (the decisions that are expensive to change later), then one floor at a time. Only the current floor is charted in detail. |
| A cleared map still needs `to-spec` and `to-tickets`, and detail is lost at each hand-off. | **Build tickets are the output.** Each floor ends with a short spec and ready-for-agent tickets that link back to the decisions they rest on. |

## Who decides what

Facts are the agent's job; decisions are yours, but not every decision needs you.

- **Facts:** research subagents look them up. You're never asked for something the agent could find. Research doesn't see the ticket's leaning, so it can't argue for an answer (from QRSPI).
- **Two-way doors** (cheap to change later) at *Confident* or *Likely*: the agent decides and records the decision as **tentative**. Tentative decisions appear on the page already filled in; ignoring them accepts them.
- **One-way doors** (labelled `load-bearing`) and anything *Unclear*: you decide. These head the page.
- **Locked** decisions change only through an explicit supersede, which lists every decision and build ticket built on the old one and flags them for revision.
- Answers already given (closed decisions, ADRs, the project's docs) pre-fill matching cards, so nothing is asked twice.
- After a prototype, the agent never picks the winning variation itself.

## Card format

One card per decision, short by rule:

- the question, in one line, worded so that accepting means "yes" to the recommendation;
- the recommendation, with 2–4 options when there are real alternatives;
- **evidence:** cited files, research notes or a prototype link;
- **if wrong:** what breaks, and how hard it is to undo;
- **confidence:** Confident, Likely or Unclear;
- **unblocks:** the tickets that wait on it.

The full format, with field limits and the stored block, is in [docs/card-format.md](docs/card-format.md).

For load-bearing floors, the page also shows a **structure outline**: types, signatures and module boundaries, 100–200 lines at most. It reads faster than prose and steers the plan toward vertical slices (Horthy: models default to layer-by-layer plans).

## Floor lifecycle

1. **Chart** the floor's decision tickets; the rest stays fog in the floor epic's notes.
2. **Sweep** rounds until the floor's frontier is empty.
3. **Spec:** collapse the floor's decisions into a short spec in the floor epic (problem, user stories, implementation decisions, test seams), as `to-spec` does.
4. **Tickets:** slice the spec into build tickets that pass the readiness check below, review the breakdown on one page (granularity, blockers, merge or split), then publish.
5. **Build** happens outside surveyor, by agents pulling the build queue from your tracker.
6. **Intake:** before charting the next floor, read the closed build tickets and the changed code, and write back what was learned: decisions the build proved wrong, new fog, glossary terms. Then chart the next floor.

## Ready-for-agent check

A build ticket is published only when it:
- is a vertical slice through every layer, demoable on its own, sized to one fresh context (wide refactors use expand–contract, as in `to-tickets`);
- states what to build from the user's side, with testable acceptance criteria and its test seam;
- names its blockers;
- links the decision tickets it rests on, none of them still open;
- uses the project's glossary terms, with no file paths, and code only where a prototype encoded a decision (a schema, a state machine, a type).

Build tickets live in whichever tracker you supplied, so the team's agents and people pull them from where they already work.

## Measuring it

Every round records:
- human minutes per locked decision;
- cards accepted versus corrected;
- locked decisions later superseded;
- build tickets reopened or reworked.

These are the numbers that say whether surveyor beats wayfinder.

## Task tracking: your issue tracker

surveyor does not own an issue tracker. You supply one when you chart a map: beads, GitHub Issues, Linear, Jira or another. surveyor reaches it through a small **tracker adapter**: one reference doc per tracker that turns each surveyor operation below into that tracker's commands or API calls. The skills only ever name the operations, never a tracker's commands.

The map is stored in the tracker you chose, not as a copy in surveyor. If a tracker lacks a feature, the adapter falls back to what is shown in the last column.

| surveyor operation | what it must do | beads adapter ([spike](docs/research/beads-spike.md), `bd` 1.3.4) | fallback |
|---|---|---|---|
| Map | a parent item holding the destination and notes | an epic labelled `survey:map` | a labelled issue or project |
| Floor | a child of the map with exit criteria and a spec | a child epic labelled `survey:floor`; exit criteria in `--acceptance` | a labelled child issue; exit criteria as a checklist in its body |
| Floors above the current one | hidden from every queue until the lower floor closes | `bd dep <floor-n> --blocks <floor-n+1>` (a blocked epic hides its children; `bd defer` does not) | surveyor filters out any floor whose lower floor is still open |
| Decision ticket | a child of its floor with a kind (`grilling`, `prototype`, `research`, `task`), plus `load-bearing` for a one-way door | type `decision`, labels `survey:<kind>` | issue labels |
| Tentative vs locked | marked until you accept or the round closes | label `tentative` | label |
| Build ticket | a child of its floor, marked `ready-for-agent`, linked to the decisions it rests on | type `task` or `feature`, decisions as dependencies | label, plus links in the body |
| Blocking | A blocks B | `bd dep <A> --blocks <B>` | native "blocked by" links, or a list in the body |
| Frontier | open, unblocked, unclaimed decisions on a floor | `bd ready --parent <floor> --type decision --unassigned` | surveyor computes it from the full map |
| Build queue | unblocked build tickets that are not under revision | `bd ready --parent <floor> --label ready-for-agent --exclude-label needs-revision` | surveyor computes it from the full map |
| Claim | take a ticket off the frontier | `bd ready --claim` (atomic) | assign to self |
| Resolve | close with a one-line decision, details as a comment, list what it unblocked | `bd close <id> --reason "..." --suggest-next`, `bd comment` | close and comment; surveyor recomputes the frontier |
| Ticket surfaced by an answer | records where it came from without blocking | `--deps discovered-from:<id>` | a "from #id" line in the body |
| Changed decision | closes the old decision, points its dependents at the new one, marks them `needs-revision` | `bd supersede <old> --with <new>`, then surveyor moves each `blocks` dependent (`bd dep list <old> --direction up`) | close as superseded and relink by hand |
| Out of scope | closed with a reason | `out-of-scope` label and a reason | the same |
| Waiting for your answers in a sweep | the round's reconcile waits until *Submit round* | a human `bd gate` that the viewer resolves | surveyor's own round state file |
| Whole map for the viewer | one read of every item, its fields and links | `bd list --all --json`, `bd graph <map> --json` | the adapter normalizes the tracker's export to the same JSON |

Every adapter writes children without inheriting the parent's labels (in beads: `--no-inherit-labels`) and strips personal fields such as owner emails before anything leaves the machine.

The fog (**Not yet specified**) stays prose in each floor's notes, as in wayfinder: it isn't sharp enough to be a ticket.

## Planned layout

Follows this repo's convention, like `learn/` and `hostwright/`:

```
surveyor/
  .claude-plugin/plugin.json
  skills/surveyor/SKILL.md        # /survey chart | sweep | dive | floor | view
  skills/surveyor/reference/      # one doc per mode, loaded on demand
  skills/surveyor/trackers/       # one adapter doc per issue tracker (beads first)
  web/                            # the pages viewer: static HTML/JS + a node:http server (no deps)
  docs/research/                  # prior art
  install.sh, README.md, CLAUDE.md, VERSION
```

## Open questions

- Dives: answered in the browser by a subagent, in a second terminal session, or both.
- Sweep reconcile: how much the agent may change on its own (rewording or closing moot tickets) versus asking first.
- Size triage: what signals tell small from medium from large, and whether you confirm the call.
