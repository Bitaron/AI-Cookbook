---
name: evans-ddd
description: Evans-style domain-driven design questions and model notes: bounded contexts, context maps, core vs generic subdomains, aggregates, and iterating the model against scenarios. Use alongside grilling and domain-modeling when designing a domain.
---

Supply the *what* of a domain-design interview: which questions to put on the frontier and which files to write. `grilling` owns the interview format and `domain-modeling` owns `GLOSSARY.md`, `GLOSSARY-MAP.md` and ADRs; this skill extends their formats and runs inside their rounds.

The leading word is *depth*: grilling depth goes where the business is distinctive. Core gets the full treatment, supporting gets medium depth, generic gets one question.

## Each round

1. **Place the question.** For every open topic, tag the level its frontier sits at, and load only that level's file:
   - **strategic**: what is core? → [STRATEGIC.md](STRATEGIC.md)
   - **contexts**: where are the boundaries, and how do contexts relate? → [CONTEXTS.md](CONTEXTS.md)
   - **tactical**: what is the consistency boundary? → [TACTICAL.md](TACTICAL.md)

   Work top-down. A topic reaches tactical only once its context is settled **and** classified core; until then its frontier stays at the level above. Done when every frontier question carries a level tag.

2. **Feed the frontier.** Turn the level's checklist into `grilling` questions, each with a recommended answer, sized by *depth*. Look facts up in the code and existing glossary files first, and fold what you find into the recommendation. Done when the round is handed to `grilling` in its format.

3. **Write as it settles.** The moment a decision settles, write it down; create each file lazily, on its first entry:
   - terms → `GLOSSARY.md`, by `domain-modeling`'s rules (language only);
   - contexts, their class and relationships → `GLOSSARY-MAP.md`, as extended in CONTEXTS.md;
   - aggregates, invariants, events, value objects → `<context>/MODEL.md`, per [MODEL-FORMAT.md](MODEL-FORMAT.md);
   - ADRs → upstream's three-part test, unchanged.

   Done when everything settled this round lives in a file, and chat holds nothing that a file lacks.

4. **Whirlpool, when it earns it.** Before a hard-to-reverse decision, or any decision in a core context, counts as settled, load [WHIRLPOOL.md](WHIRLPOOL.md) and run it. Other decisions settle on the user's answer alone.
