# Tactical level: the consistency boundary

For settled core contexts only (supporting ones only when the user asks). Quotes are from Eric Evans, *Domain-Driven Design Reference* (2015), © Eric Evans, licensed CC BY 4.0. The aggregate questions paraphrase the DDD Crew Aggregate Design Canvas.

Every name settled here is a glossary term first: add it to `GLOSSARY.md`, then use it in `MODEL.md`.

## Entity or value object

- Does this thing keep its identity while its attributes change, and would two with identical attributes still be different? → **entity**. Evans: "When an object is distinguished by its identity, rather than its attributes, make this primary to its definition in the model."
- Do only its attributes matter, and can it be replaced whole rather than edited? → **value object**. Evans: "When you care only about the attributes and logic of an element of the model, classify it as a value object. … Treat the value object as immutable."

Recommend value object whenever identity has no business meaning (money, a date range, a loan period).

## Aggregate

Start from the invariant, then grow the boundary around it:

1. **Invariant**: which rule must be true *immediately* after every command, never even briefly broken? ("A member never has more than five active loans.")
2. **Boundary**: whatever must change atomically to keep that rule is inside; one entity is the root. Everything else is held by id and catches up eventually. Evans: "Within an aggregate boundary, apply consistency rules synchronously. Across boundaries, handle updates asynchronously."
3. **States**: what states does it pass through, and how does each change which commands it accepts? Many states hint the boundary is too wide; almost none hint the rules live elsewhere.
4. **Commands**: every command it handles.
5. **Events**: every event each command produces. A command with no event, or an event no command produces, is a gap.
6. **Relaxed rules**: if a rule was moved outside to cut contention, what policy corrects a violation afterwards? Many such policies mean logic has leaked out.
7. **Contention and size**: how many users or processes send commands to one instance at once, and how large does one instance grow over its life? High contention → shrink the boundary; unbounded growth → split by time or lifecycle.

Recommend the smallest boundary that keeps the invariant true.

## Domain events

What happened that the business cares about? Name it in the past tense, in the ubiquitous language (`LoanOverdue`, `HoldPlaced`). Evans: "Model information about activity in the domain as a series of discrete events." Events usually cross context boundaries; check each against the context map.

## Domain service

An operation that belongs to no single entity or value object, such as moving a reservation between two branches. Evans: "When a significant process or transformation in the domain is not a natural responsibility of an entity or value object, add an operation to the model as a standalone interface declared as a service." Its name becomes a glossary term.

## Repository and factory

Raise these only when the user is already working at code level: one repository per aggregate root that needs global access, a factory when creating an aggregate takes real rules.

## Supple design

When reviewing existing code against the model, check for:

- **Intention-revealing names**: Evans: "Name classes and operations to describe their effect and purpose, without reference to the means by which they do what they promise."
- **Side-effect-free functions**: logic that returns answers separated from simple commands that change state.
- **Assertions**: invariants stated as tests where the language can't state them directly. Evans: "Assertions define invariants on aggregates."

Surface a mismatch as a finding, the way `domain-modeling` cross-references code.
