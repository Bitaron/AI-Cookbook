# surveyor

> **Status: design.** Nothing is implemented yet. This README is the proposal.

Plan an effort too big for one Claude Code session, the way a building goes up: survey the site, lay the foundation, then plan and build one floor at a time. You read and answer decisions in a browser, not in the terminal.

surveyor is an upgraded take on Matt Pocock's **wayfinder** skill:
- Original skill: [mattpocock/skills › skills/engineering/wayfinder](https://github.com/mattpocock/skills/tree/main/skills/engineering/wayfinder)
- Its guide and FAQ: [aihero.dev/skills-wayfinder](https://aihero.dev/skills-wayfinder)

It keeps wayfinder's core ideas: a destination fixed first, a map of decision tickets, the fog of war, the frontier, and planning before building. It changes four things that make wayfinder slow to use.

## What changes from wayfinder

| Pain with wayfinder | surveyor |
|---|---|
| Long explanations are hard to read in a terminal; diagrams are limited and there's no animation. | **Browser viewer.** Each ticket gets a briefing page with diagrams, step-through animations and option cards. The terminal shows two lines per step. |
| A deep dive on one question either needs a new session or buries the original question and wastes tokens. | **Dives.** A side session loads only that ticket and the decisions it depends on, then writes a short summary back to the ticket. The main session reads only the summary. |
| Working one ticket per session is slow. | **Sweep rounds.** Claude briefs every frontier ticket in parallel, you answer them all on one page, then one pass reconciles the answers: it catches conflicts, rewrites tickets the answers made moot, and opens the next round. |
| The whole project is one huge, foggy map. Charting 27 tickets up front goes stale (wayfinder's FAQ reports exactly this). | **Floors.** Foundation first (a walking skeleton plus the decisions that are expensive to change later), then one floor at a time. Only the current floor is charted in detail; each floor is built and reviewed before the next is planned. |

Smaller fixes, also taken from wayfinder's FAQ:
- A fixed, short briefing format (question, 2–4 options, a recommendation, what it unblocks), against "every question is three paragraphs long".
- The plan/execute switch belongs to you. The agent can't grant itself execution by writing a line into the map's Notes.
- After a prototype, the agent never picks the winning variation itself.
- Decisions are **tentative** or **locked**. Changing a locked one is an explicit supersede that lists what was built on it.

## Task tracking: beads

The map lives in [beads](https://github.com/steveyegge/beads) (`bd`), a git-backed issue tracker built for agents, instead of GitHub Issues or loose markdown. beads already has most of the needed parts:

| surveyor concept | beads |
|---|---|
| Map | an epic labelled `survey:map`; destination and notes in its description |
| Floor | a child epic of the map labelled `survey:floor`; exit criteria in `--acceptance` |
| Floors above the current one | `bd defer`, so they stay out of `bd ready` until their turn |
| Decision ticket | an issue of type `decision`, child of its floor, labelled `survey:grilling`, `survey:prototype`, `survey:research` or `survey:task`; `load-bearing` when it's expensive to change |
| Blocking | `bd dep <blocker> --blocks <blocked>` |
| Frontier | `bd ready --parent <floor> --type decision --unassigned` |
| Claim | `bd ready --claim` (atomic), or `bd assign` |
| Resolve | `bd close <id> --reason "<one-line decision>" --suggest-next`, with detail in `bd comment` |
| Ticket surfaced by an answer | `--deps discovered-from:<id>` |
| Changed decision | `bd supersede <old> --with <new>` |
| Out of scope | close with the `out-of-scope` label and a reason |
| Waiting for your answers in a sweep | a human `bd gate` that the browser's *Submit round* closes |
| Dependency picture | `bd graph`, and `bd list --json` for the viewer |

The fog (**Not yet specified**) stays prose in each floor epic's notes, as in wayfinder: it isn't sharp enough to be a ticket.

## Planned layout

Follows this repo's convention, like `learn/` and `hostwright/`:

```
surveyor/
  .claude-plugin/plugin.json
  skills/surveyor/SKILL.md        # /survey chart | sweep | dive | floor | view
  skills/surveyor/reference/      # one doc per mode, loaded on demand
  hooks/                          # guards the plan/execute switch
  web/                            # the browser viewer
  install.sh, README.md, CLAUDE.md, VERSION
```

## Open questions

- Viewer stack: reuse `learn`'s browser runtime (Bun; animations, Mermaid, zoom, right-click *Ask*), or a dependency-free page over `bd ... --json`.
- Dives: answered in the browser by a subagent, in a second terminal session, or both.
- Sweep reconcile: how much the agent may change on its own (rewording or closing moot tickets) versus asking first.
