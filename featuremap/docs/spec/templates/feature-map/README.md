---
checked: "{{commit}}"
---
# {{System name}} feature map

<!-- fill: One paragraph: what the system is for and who it serves (link actors to actors.md). The only part of the map that sells. Ends with one tag. -->
{{What the system is for, and who it serves.}} {{[tag]}}

## System story

<!-- fill: A few short paragraphs on how the system is built, written by asking "Is that all?" until no new feature or way in appears (WELC ch. 17). Each paragraph ends with one tag. Write this section last in a discovery run. -->
{{How the system is built, in a few short paragraphs.}} {{[tag]}}

## Features

<!-- fill: One H3 per area, matching each feature's `area` front matter. Under it, one bullet per feature: link, one line on what a user can do, and a "Read when" line. Every features/<id>/ folder appears exactly once. -->
### {{Area}}

- [{{Feature name}}](features/{{feature-id}}/README.md): {{what a user can do with it}}. Read when {{the situation that sends a reader here}}.

## Baseline preconditions

<!-- fill: pstack's baseline: how to launch the app in a disposable, isolated state, seed data, tools on PATH, the doctor command that proves which instance is driven. With no verify skill yet, write a "None:" line saying no harness exists. -->
- {{Precondition every recipe relies on.}}

## Driving conventions

<!-- fill: pstack's rules for driving recipes: start from baseline, preferred handles (ARIA roles, stable ids), literal commands, cleanup after mutations. -->
- {{Convention.}}

## Proof and skip reporting

<!-- fill: What a run must capture as proof for UI, CLI and API actions and for mutations, and how an unreachable path is reported (attempted command + unmet precondition). Never report a skipped entry point as verified through another path. -->
- {{Proof or skip rule.}}

## Feature entry contract

Each `features/<feature-id>/README.md` starts with an H1 and one paragraph on the user-visible behaviour, then exactly four H2 sections in this order:

1. `Sub-features` lists short ids with one line for each behaviour.
2. `How to get to it (user POV)` lists every user entry point.
3. `Driving it with <harness>` starts with `Preconditions:` and uses labelled bullets that pair each user action with an exact command and observable result.
4. `Gotchas` lists traps that can waste or invalidate a verification run.

The user file holds no implementation detail. Usage flows and dependencies are in the feature's `flows.md`; the technical deep dive is in its `internals.md`.

## Map conventions

Every claim ends with one evidence tag:

- `[Verified: <run-id>]`: driven live and observed; the proof is in `runs/<run-id>.md`.
- `[Traced: <anchor>]`: read in the code at the file's `checked` commit. In a feature's user file it is a bare `[Traced]`, and its anchors are in that feature's `internals.md`.
- `[Inferred: <basis>]`: reasoned from indirect signs, with the basis given.
- `[Unknown: Q<n>]`: looked for and not found; see [open-questions.md](open-questions.md).

The source code is the source of truth: when the map and the code differ, the map is wrong. `checked:` in each file's front matter is the commit its claims were last checked against. Shared facts have one home each: [glossary](glossary.md), [actors](actors.md), [entities](entities.md), [systems](systems.md). [flows.md](flows.md) and [matrix.md](matrix.md) are generated; never edit them by hand.

## Renamed features

<!-- fill: One line per rename, `old-id → new-id`, so old links still resolve. While there are none, delete this whole section, heading included. -->
- `{{old-id}}` → `{{new-id}}`
