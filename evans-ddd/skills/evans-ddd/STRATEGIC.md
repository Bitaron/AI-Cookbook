# Strategic level: what is core?

Ask these before any boundary or aggregate question on the same topic. Quotes are from Eric Evans, *Domain-Driven Design Reference* (2015), © Eric Evans, licensed CC BY 4.0.

## Domain vision statement

One short paragraph: what the core gives, to whom, and why it matters. Evans: "Write a short description (about one page) of the core domain and the value it will bring, the 'value proposition.' Ignore those aspects that do not distinguish this domain model from others." Keep it to a paragraph here.

- Ask once per repo: skip it when `GLOSSARY-MAP.md` (or the single `GLOSSARY.md`) already opens with one.
- Offer to write it directly under the title of `GLOSSARY-MAP.md`, or of `GLOSSARY.md` when there is a single context. Revise it when a *breakthrough* changes what is core.

## Subdomain classification

Classify each subdomain or context as **core**, **supporting** or **generic**. Place it on two axes (the idea behind the DDD Crew Core Domain Charts):

- **Differentiation**: how hard would it be for a competitor to match this? Does doing it well win customers, and does doing it badly damage the brand?
- **Complexity**: how much specialised domain knowledge, rules and change does it carry?

High on both → core. Low differentiation, real complexity → generic (someone has solved it; buy or borrow it). Low differentiation, simple but specific to this business → supporting. High differentiation, still simple → core that may grow, or a quick win to watch.

Questions to put on the frontier:

- What does this business do that its competitors can't easily copy?
- Which parts could be bought, rented, or replaced by a library or SaaS tomorrow without customers noticing?
- Which parts are necessary and specific to this business, but not why customers choose it?

Record the class as a tag on each context line in `GLOSSARY-MAP.md` (format in CONTEXTS.md). For a single-context repo, the class goes in the glossary's one-line description.

## Depth rule

*Depth* follows the class:

| Class | Depth on the frontier |
|---|---|
| core | Full: every level, scenarios, whirlpool on its decisions, tactical model once settled. |
| supporting | Medium: language and boundaries; tactical only if the user asks. |
| generic | One question: **buy, borrow or build?**, asked in the round right after the class settles. When it hinges on an unknown fact (an existing system, a vendor), ask it anyway with a conditional recommendation. Then record the choice (and an ADR if it carries lock-in) and move on. |

Evans on generic subdomains: "Also consider off-the-shelf solutions or published models for these generic subdomains." On the core: "Make the core small."

## Highlighted and segregated core

When the core is tangled with generic or supporting parts (the same module, table or service does both), ask whether to separate it:

- **Highlighted core**: mark what is core so anyone can tell in from out. Evans: "Make it effortless for a developer to know what is in or out of the core." The cheap version here is the class tag and the vision statement.
- **Segregated core**: actually pull it apart. Evans: "Refactor the model to separate the core concepts from supporting players (including ill-defined ones) and strengthen the cohesion of the core while reducing its coupling to other code."

Recommend highlighting first; recommend segregating when the tangle is already slowing core changes. A segregation decision is usually ADR-worthy.
