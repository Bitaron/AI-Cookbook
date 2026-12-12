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

For load-bearing floors, the page also shows a **structure outline**: types, signatures and module boundaries, 100–200 lines at most. It reads faster than prose and steers the plan toward vertical slices (Horthy: models default to layer-by-layer plans).

## Floor lifecycle

1. **Chart** the floor's decision tickets; the rest stays fog in the floor epic's notes.
2. **Sweep** rounds until the floor's frontier is empty.
3. **Spec:** collapse the floor's decisions into a short spec in the floor epic (problem, user stories, implementation decisions, test seams), as `to-spec` does.
4. **Tickets:** slice the spec into build tickets that pass the readiness check below, review the breakdown on one page (granularity, blockers, merge or split), then publish.
5. **Build** happens outside surveyor, by agents pulling `bd ready`.
6. **Intake:** before charting the next floor, read the closed build tickets and the changed code, and write back what was learned: decisions the build proved wrong, new fog, glossary terms. Then chart the next floor.

## Ready-for-agent check

A build ticket is published only when it:
- is a vertical slice through every layer, demoable on its own, sized to one fresh context (wide refactors use expand–contract, as in `to-tickets`);
- states what to build from the user's side, with testable acceptance criteria and its test seam;
- names its blockers;
- links the decision tickets it rests on, none of them still open;
- uses the project's glossary terms, with no file paths, and code only where a prototype encoded a decision (a schema, a state machine, a type).

Build tickets can also be exported to the team's tracker (GitHub, Linear or Jira) with one command.

## Measuring it

Every round records:
- human minutes per locked decision;
- cards accepted versus corrected;
- locked decisions later superseded;
- build tickets reopened or reworked.

These are the numbers that say whether surveyor beats wayfinder.

## Task tracking: beads

The map lives in [beads](https://github.com/gastownhall/beads) (`bd`), a git-backed issue tracker built for agents, instead of GitHub Issues or loose markdown. beads already has the needed parts (checked against `bd` 1.3.4 in [a spike](docs/research/beads-spike.md)). Every child is created with `--no-inherit-labels`, because `--parent` otherwise copies the parent's labels:

| surveyor concept | beads |
|---|---|
| Map | an epic labelled `survey:map`; destination and notes in its description |
| Floor | a child epic of the map labelled `survey:floor`; exit criteria in `--acceptance`, spec in its description |
| Floors above the current one | `bd dep <floor-n> --blocks <floor-n+1>`: a blocked epic hides all its children from `bd ready` until the lower floor closes (`bd defer` on an epic does not) |
| Decision ticket | type `decision`, child of its floor, labelled `survey:grilling`, `survey:prototype`, `survey:research` or `survey:task`; `load-bearing` when it's a one-way door |
| Tentative vs locked | label `tentative` until you accept or the round closes |
| Build ticket | type `task` or `feature`, child of its floor, labelled `ready-for-agent`; decisions it rests on linked as dependencies |
| Blocking | `bd dep <blocker> --blocks <blocked>` |
| Frontier | `bd ready --parent <floor> --type decision --unassigned` |
| Build queue | `bd ready --parent <floor> --label ready-for-agent --exclude-label needs-revision`, so builders never see decision tickets |
| Claim | `bd ready --claim` (atomic), or `bd assign` |
| Resolve | `bd close <id> --reason "<one-line decision>" --suggest-next`, with detail in `bd comment` |
| Ticket surfaced by an answer | `--deps discovered-from:<id>` |
| Changed decision | `bd supersede <old> --with <new>`, then surveyor rewires each `blocks` dependent (`bd dep list <old> --direction up`) onto the new decision and labels it `needs-revision`; beads alone leaves them pointing at the closed one |
| Out of scope | close with the `out-of-scope` label and a reason |
| Waiting for your answers in a sweep | a human `bd gate` that the browser's *Submit round* closes |
| Dependency picture | `bd graph <map> --json` (precomputed layout) and `bd list --all --json` (one call, the whole map; empty fields are omitted) for the viewer |

The fog (**Not yet specified**) stays prose in each floor epic's notes, as in wayfinder: it isn't sharp enough to be a ticket.

## Planned layout

Follows this repo's convention, like `learn/` and `hostwright/`:

```
surveyor/
  .claude-plugin/plugin.json
  skills/surveyor/SKILL.md        # /survey chart | sweep | dive | floor | view
  skills/surveyor/reference/      # one doc per mode, loaded on demand
  web/                            # the pages viewer: static HTML/JS + a node:http server (no deps)
  docs/research/                  # prior art
  install.sh, README.md, CLAUDE.md, VERSION
```

## Open questions

- Dives: answered in the browser by a subagent, in a second terminal session, or both.
- Sweep reconcile: how much the agent may change on its own (rewording or closing moot tickets) versus asking first.
- Size triage: what signals tell small from medium from large, and whether you confirm the call.
