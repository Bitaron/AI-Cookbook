# MODEL.md format

`MODEL.md` holds a context's tactical model, the part `GLOSSARY.md` must stay free of. It sits next to that context's `GLOSSARY.md` (the repo root for a single context). Create it lazily, the first time a tactical decision settles in a core context.

## Structure

```md
# {Context} model

## Agent card
<At most 15 lines: each aggregate and the invariant it guards, the events this context emits, and what other contexts may and may not touch. This is the part a coding agent loads.>

## Aggregates

### {Aggregate}
- **Invariant:** …
- **States:** … (only when it has a lifecycle)
- **Commands:** …
- **Events:** …
- **Holds by id:** …

## Value objects
- **{Name}:** …

## Policies
- `{Event}` → {command or reaction}, one line each (only for reactions that cross aggregates, and corrective policies for relaxed invariants)
```

## Rules

- **Glossary terms only.** A new word goes to `GLOSSARY.md` first, then here.
- **Model, not implementation.** Leave out file paths and code; the one exception is a type or state machine a prototype has already settled.
- **Short.** One line per invariant, command list or event list. The rationale lives in ADRs; link one when it exists.
- **Card first.** Update the agent card in the same edit as any aggregate below it, so the two never disagree.
- Add `## Policies` once a cross-aggregate reaction settles, and `## Domain services` once a service settles.
