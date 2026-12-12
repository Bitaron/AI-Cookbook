# Whirlpool: stress-test a decision before it settles

Run this for a hard-to-reverse decision or any decision in a core context. It adapts Eric Evans's *Model Exploration Whirlpool* (domainlanguage.com/ddd/whirlpool, CC BY-SA; paraphrased here) to a grilling round. The whirlpool circles **scenario → model → code probe → challenge with a new scenario**, around a centre that harvests and documents what survives.

## The loop

1. **Scenario.** Get one concrete, specific story in the domain's words: names, amounts, dates. Take it from the user or the code; if there is none, propose one and ask whether it is realistic. Aim it at the hard part and at the core: a story that only exercises the easy path proves nothing.
2. **Model.** Tell the story through the current model, using only glossary terms and the current context, aggregate and event names. Walk it as events and state changes. Every step that needs a word the glossary lacks, or a rule no aggregate owns, is a gap in the model. Propose the model that closes it.
3. **Code probe** (when code exists). Check the code can tell the same story: same names, same states, same rule in one place. A mismatch is a finding to surface, as `domain-modeling` already does. A cheap throwaway prototype counts as a probe too.
4. **Challenge.** Propose the scenario most likely to break the model: an edge case, two users at once, a time boundary (midnight, a closed day, an expiry), or a story crossing two contexts. Put it to the user as the next `grilling` question, with the recommended answer the current model gives.
5. **Harvest and document.** Keep the scenario as a reference scenario and the model change with its rationale, in the files SKILL.md names. Let the rest of the exploration go.

Done when the model tells the challenge scenario using only existing words, or when the break is recorded and a new model is proposed.

## Breakthrough

A scenario that breaks the model is a *breakthrough*: the start of refactoring toward deeper insight. Evans: "Refactoring can also be motivated by an insight into the domain and a corresponding refinement of the model or its expression in code." When it happens:

- propose the new model as the next round's recommendation;
- mark each replaced term as superseded (below);
- offer an ADR if upstream's three-part test passes;
- revisit the vision statement and the core classification if the breakthrough moves what is core.

## Superseded terms

An extension of the upstream glossary format. Add one line under the new term:

```md
**Loan**:
A copy of a title lent to a member until its due date.
_Avoid_: Checkout, borrowing
_Superseded_: Checkout (since ADR-0003)
```

`_Superseded_: <old term> (since <date or ADR>)` records history: coding agents use the new term in new code and propose renames for the old one. `_Avoid_` stays as upstream defines it, the style rule.
