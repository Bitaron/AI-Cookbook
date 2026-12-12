# evans-ddd

Grill a design in the style of Eric Evans's *Domain-Driven Design*: ubiquitous language, core vs supporting vs generic subdomains, bounded contexts and context maps, aggregates, and iterative modelling through the model exploration whirlpool.

It sits **on top of** Matt Pocock's [skills](https://github.com/mattpocock/skills) and changes none of them. `grilling` still runs the interview (frontier rounds, numbered questions, a recommended answer each). `domain-modeling` still owns `GLOSSARY.md`, `GLOSSARY-MAP.md` and ADRs. `evans-ddd` only adds *what* to ask and *what to write*.

## Install

Needs the `mattpocock-skills` plugin (for `grilling` and `domain-modeling`).

```sh
claude --plugin-dir ./evans-ddd   # load it from this folder
```

## The two skills

| Skill | Invoked by | What it does |
|---|---|---|
| `/grill-with-ddd` | you | Loads `grilling`, `domain-modeling` and `evans-ddd` together, like `grill-with-docs` with DDD added. |
| `evans-ddd` | the model, or other skills | Tags each frontier question as strategic, contexts or tactical, feeds `grilling` the right checklist, writes files as decisions settle, and runs the whirlpool on core and hard-to-reverse decisions. Wayfinder's grilling tickets and surveyor can reach it too. |

How deep it goes follows the subdomain class: **core** gets everything, down to aggregates; **supporting** gets language and boundaries; **generic** gets one question, "buy, borrow or build?".

## What it writes

| File | Holds |
|---|---|
| `GLOSSARY.md` | Language only, as upstream requires. Adds one optional line per term: `_Superseded_: <old term> (since <date or ADR>)`. |
| `GLOSSARY-MAP.md` | Upstream's map, plus a class tag on each context (`(core)`) and a context-map pattern and direction on each relationship. An optional domain vision statement at the top. |
| `<context>/MODEL.md` | The tactical model of a core context: an agent card, then aggregates (invariant, commands, events, what it holds by id) and value objects. |
| `docs/adr/` | Upstream's ADRs, by upstream's three-part test. |

All files are created lazily.

## Attribution

- Pattern summaries quoted in `skills/evans-ddd/` come from Eric Evans, [*Domain-Driven Design Reference: Definitions and Pattern Summaries*](https://www.domainlanguage.com/ddd/reference/) (2015), © Eric Evans, Domain Language, Inc., licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- `WHIRLPOOL.md` paraphrases Eric Evans's [Model Exploration Whirlpool](https://www.domainlanguage.com/ddd/whirlpool/) (CC BY-SA); no text is copied.
- The context, aggregate and classification questions paraphrase the DDD Crew's [Bounded Context Canvas](https://github.com/ddd-crew/bounded-context-canvas), [Aggregate Design Canvas](https://github.com/ddd-crew/aggregate-design-canvas), [Context Mapping](https://github.com/ddd-crew/context-mapping) and [Core Domain Charts](https://github.com/ddd-crew/core-domain-charts), licensed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). No text is copied from them.
- Built on Matt Pocock's [`grilling` and `domain-modeling`](https://github.com/mattpocock/skills) skills.
