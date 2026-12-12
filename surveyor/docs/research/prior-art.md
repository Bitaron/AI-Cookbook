# Prior art: cutting the planning bottleneck (2026-12-10)

How other skills, plugins and practitioners reduce the human time planning costs. Local snapshots of mattpocock/skills, pstack-claude and addyosmani/agent-skills are from 2026-12-09. Web sources are listed at the end. Talks were read through write-ups and transcripts, not watched, and GSD and Spec Kit details come from package mirrors, so check them before relying on exact wording.

## Has wayfinder itself moved?

Barely, between 2026-11-07 and 2026-12-09. Prototype tickets now follow the `prototype` skill, and the GitHub frontier query reads the map's sub-issues through the API. It still resolves one ticket per session, has no viewer or floors, and hands a cleared map to `to-spec`. Its FAQ still lists as open: verbose questions, stale 27-ticket maps, the agent granting itself execution through Notes, and the agent picking a prototype winner.

The bigger change is in `grilling`, which wayfinder calls for its default ticket type. Since #593 it asks every ready question in one numbered round, each with a recommended answer, worded so "yes" accepts (#1193). 13 questions land in about 3 rounds. Facts go to background subagents; only questions downstream of a running lookup wait for it.

Forks seen on the web are light: KrishP147/skills (a planning front end on GitHub dependencies), selfos-skills (a Decision Log as the canonical store), phalbohr (a mirror). None uses beads or a browser.

## Skills and plugins

| Tool | How it cuts human time | Take for surveyor |
|---|---|---|
| **GSD assumptions mode** | An analyzer subagent reads 5–15 files and drafts assumptions with evidence ("why this way"), a consequence ("if wrong") and a confidence (Confident, Likely, Unclear). One gate: "These all look right?" The user corrects only what's wrong. Stated goal: "~2-4 corrections vs ~15-20 questions". Under `--auto`, Unclear items take the recommended option. | Assumption cards as the default unit. |
| **GSD `--power`** | All questions generated up front into JSON plus HTML; the user answers offline, then sends `refresh` or `finalize`. No defaults or confidence. | Confirms the async browser page; add the defaults GSD lacks. |
| **GSD discuss (Hermes)** | 3–4 phase-specific open areas, not generic ones; areas decided in earlier phases are pre-answered from earlier CONTEXT.md files; saves progress after each area. | Pre-fill cards from closed decisions and ADRs. |
| **Spec Kit `/clarify`** | At most 5 questions, only ones that change architecture, data, task breakdown, tests, UX, operations or compliance; recommended option first; "yes" accepts; stops at once if nothing is unclear. | Cap each round; ask only questions that change the plan. |
| **Kiro** | Requirements in EARS form; on request, checks requirements for conflicts and gaps before design; a requirement change refreshes the design and tasks. | The reconcile pass. |
| **QRSPI** (HumanLayer; community plugins such as qrspi-plus) | Question → Research → Structure → Plan → Implement, one artifact on disk per phase, context under 40%. Research never sees the ticket, so it can't be biased. Humans review the research and the structure. | Unbiased research subagents; structure outlines as the review artifact. |
| **Compound Engineering** (Every) | Plan and review take ~80% of the time; parallel research agents during planning; a "compound" step writes learnings back. | The intake step between floors. |
| **Superpowers** | Brainstorm → design doc → plan in 2–5-minute steps; one human approval before building; a fresh subagent per task. | One approval point per floor. |
| **pstack `never-block-on-the-human`** | Reversible choices: decide, carry on, report. Only irreversible ones need confirmation. | Two-way doors are decided by the agent as tentative. |
| **pstack `architect`** | Sketch types, signatures and module boundaries before code; keep the sketch current with accepted deviations. | Structure outline for load-bearing floors. |
| **mattpocock `to-tickets`** | Vertical tracer-bullet slices, blocking edges, a quiz on the breakdown, `ready-for-agent`. | The ready-for-agent check. |
| **beads planners** (beads-plan, plan-to-beads, tbd) | Turn a plan into epics and tasks with dependencies. No decision loop. | The decision loop is surveyor's gap to fill. |

## Practitioners

- **Dex Horthy (HumanLayer).** About an hour of up-front alignment cut review "from 6hr to 20m". Humans review short artifacts (mockups, types, signatures), 100–200 lines at a time. About 40% of tasks are one-shot. Models default to horizontal plans and must be steered to vertical slices. Going fully hands-off in July 2025 cost a two-week rewrite. RPI later grew into QRSPI ("Everything we got wrong about RPI").
- **Matt Pocock** (Latent Space interview; "LIVE: The /wayfinder Demo", July 2026). Wayfinder exists because once agents ran unattended, "the planning stage became onerous". His fix so far is rounds plus recommended answers, and keeping maps scoped to a bounded destination.
- **Steve Yegge** (Gas Town; Software Engineering Daily). Agents burn through implementation plans so fast that heavy design work is needed to keep them fed. A Hacker News critic says he over-splits work into beads; others use beads alone for epic planning.
- **Boris Cherny** (creator of Claude Code). Starts most sessions in plan mode: "pour your energy into the plan so Claude can 1-shot the implementation". Has Claude update CLAUDE.md after each correction.
- **Harper Reed.** A spec built one question at a time, then `prompt_plan.md` and `todo.md`. The early, slow form that batching has since replaced.
- **Addy Osmani.** A just-sufficient spec with three tiers of boundaries. Past a point, more instructions make the model follow each one worse ("curse of instructions").
- **Field studies.** Agents became more reliable, but planning and review costs went up (a practitioner study with 21 interviews and 266 repos). Most published evidence comes from tool vendors.

## Where surveyor differs

No tool found combines:
- a decision map that spans sessions, with fog and floors;
- assumption cards with confidence and reversibility, answered in a browser;
- research and prototypes as ticket types;
- build tickets that link back to the decisions they rest on, in beads;
- an intake step that feeds each built floor into the next plan;
- metrics on the human time spent.

GSD (power and assumptions modes) and qrspi-plus each cover part of this.

## Sources

- wayfinder docs: https://github.com/mattpocock/skills/blob/main/docs/engineering/wayfinder.md
- Latent Space, wayfinder: https://latent.space/p/wayfinder-skill
- KrishP147 adaptation: https://github.com/KrishP147/skills/issues/85
- selfos Decision Log: https://github.com/jointsome0-lgtm/selfos-skills/issues/90
- GSD assumptions mode: https://cdn.jsdelivr.net/npm/@opengsd/get-shit-done-redux@1.1.0/get-shit-done/workflows/discuss-phase-assumptions.md
- GSD power mode: https://cdn.jsdelivr.net/npm/@opengsd/get-shit-done-redux@1.1.0/get-shit-done/workflows/discuss-phase/modes/power.md
- GSD discuss-phase: https://cdn.jsdelivr.net/npm/gsd-hermes@1.16.0/get-shit-done/workflows/discuss-phase.md
- Spec Kit clarify: https://raw.githubusercontent.com/github/spec-kit/main/templates/commands/clarify.md
- Kiro specs: https://kiro.dev/docs/specs/concepts
- HumanLayer, Advanced Context Engineering: https://github.com/humanlayer/advanced-context-engineering-for-coding-agents/blob/main/wsff.md
- Pragmatic Engineer, Dex Horthy: https://newsletter.pragmaticengineer.com/p/context-engineering-with-dex-horthy
- qrspi-plus: https://github.com/dfrysinger/qrspi-plus
- Compound Engineering guide: https://every.to/source-code/compound-engineering-the-definitive-guide
- Superpowers: https://github.com/obra/superpowers
- Cherny workflow (InfoQ): https://www.infoq.com/news/2026/01/claude-code-creator-workflow
- Harper Reed: https://harper.blog/2025/02/16/my-llm-codegen-workflow-atm/
- Addy Osmani, good spec: https://addyosmani.com/blog/good-spec/
- Yegge, Gas Town v1.0: https://steve-yegge.medium.com/gas-town-from-clown-show-to-v1-0-c239d9a407ec
- Maggie Appleton on Gas Town: https://maggieappleton.com/gastown
- SE Daily, Yegge: https://softwareengineeringdaily.com/2026/02/12/gas-town-beads-and-the-rise-of-agentic-development-with-steve-yegge/
- Beads planner skills: https://www.claudepluginhub.com/plugins/gastownhall-beads-plugins-beads, https://skillsmp.com/creators/gpu-cli/vz/claude-skills-plan-to-beads, https://github.com/jlevy/tbd/wiki
