# Spec: evidence and confidence

This spec says how the map records how sure it is of each claim, how old that knowledge is, and where the code does something other than what was meant. It decides beads fm-xl0.3. File locations come from [map-layout.md](map-layout.md).

**Status:** proposed 2026-12-12. The defaults below were chosen by the implementing agent from the research notes. Each carries its reason, so a reviewer can reverse one choice on its own.

The model rests on three ideas from the books note ([§3.2, 3.3, 3.12](../research/books-refactoring-and-legacy-code.md#3-what-this-means-for-featuremap)):
- the map records **actual** behaviour, and keeps **intended** behaviour apart;
- **Verified** means a characterization recipe was run and its result observed;
- a feature with no recipe or test cannot be fully trusted, so coverage is a confidence signal.

## The four levels

| Level | Means | It must cite | Who may set it |
|---|---|---|---|
| **Verified** | The behaviour was driven live by the verify skill and observed, with proof captured. | The run id of a run record that shows a pass for this claim | Only a verify run, through its run record |
| **Traced** | An agent read the code path end to end and the claim follows from it. | One or more code anchors that resolve at the file's `checked` commit | Any skill that read the code |
| **Inferred** | The claim is reasoned from indirect signs: names, docs, comments, conventions, a partial trace. | The basis, in a few words | Any skill |
| **Unknown** | Someone looked and could not tell. | The id of an entry in `open-questions.md` | Any skill |

**Order:** Verified > Traced > Inferred > Unknown. A group of claims (a sub-feature, a flow, a section, a feature) is only as strong as its weakest member. Tools compute group levels and never store them.

**Only observable behaviour can be Verified.** "Saving a note with an empty title is rejected with a message" can be Verified. "`NoteService.save` calls `NoteRepository.insert`" is about structure, which no live run observes, so Traced is its highest level. This keeps "Verified" meaning the same thing everywhere: we ran it and saw it.

**Inferred is kept, never dropped.** DEFRA drops what it cannot prove. On legacy code that throws away most of what is known. A labelled guess with its basis is worth more than silence, and it tells the next reader exactly what to check.

**Importance is a separate thing.** How much a feature matters (DEFRA's Criticality) is not how sure we are about it. v1 does not record importance.

## Writing a tag

Every claim carries exactly one tag. A claim is a bullet, a table row or a flow step that states what the system does or how it is built. Headings and framing sentences are not claims. Prefer bullets to paragraphs, so each claim is tagged on its own. A paragraph that makes claims ends with one tag that covers all of it.

The tag goes at the end of the claim, in square brackets:

| Level | Form | Example |
|---|---|---|
| Verified | `[Verified: <run-id>]` | `- Saving trims the title. [Verified: 2026-12-12-1]` |
| Traced | `[Traced: <anchor>, <anchor>]` | `- Titles over 200 characters are rejected. [Traced: src/notes/NoteService.java#NoteService.validate]` |
| Inferred | `[Inferred: <basis>]` | `- Archived notes are kept for 90 days. [Inferred: name of the nightly job, no caller found]` |
| Unknown | `[Unknown: Q<n>]` | `- Who can restore an archived note? [Unknown: Q7]` |

Anchors use the grammar in [map-layout.md](map-layout.md#code-anchors).

**In a feature's user file (`README.md`)** code anchors would break pstack's no-implementation rule. There:
- Traced claims are written `[Traced]` with no anchor. The anchors for each sub-feature are in the entry-points table of the same feature's `internals.md`, keyed by sub-feature id. A bare `[Traced]` whose sub-feature has no row there fails the lint.
- Verified, Inferred and Unknown tags are written as everywhere else, since a run id, a basis and a question id are not implementation details.

**In a usage flow** each step has `code:` (its anchor) and `evidence:` (its level), as fm-188.4 decided. A step with `evidence: Verified` must appear as a pass in a run record that drove that flow. The flow's `checked` field is the commit it was last checked against. No other flow fields are needed.

## Freshness

Every hand-written map file has `checked: <commit>` in its front matter: the commit that every claim in the file was last checked against. Whoever checks a file updates `checked`. Checking means re-reading the claims against the code at that commit, not only touching the date.

**Stale** is computed, never written into the file. A claim is stale when a file one of its anchors points into has changed between the map file's `checked` commit and the current commit. For a Verified claim, the run's commit is the reference point instead. A file is stale when any of its claims is. The drift check (`featuremap-maintain`, the drift hook fm-2hr.1) reports stale claims with the commits that touched their anchors.

A stale claim keeps its tag. The tag is still true as of its commit, and the reader can see that commit. In views of the whole map (the coverage view, the matrix) a stale claim counts one level lower, so the map's overall confidence falls as the code moves away from it, until someone checks again.

## Changing a level

A claim moves to a new level only with the evidence that level requires. Re-reading code can raise Inferred to Traced. Only a run can make a claim Verified.

When a verify run disagrees with the map, the journey is never weakened to make it pass (pstack's rule). The run is triaged as pstack's maintain loop does:

| Triage | Meaning | What changes in the map |
|---|---|---|
| **Doc drift** | The map was wrong, and the app does what it was built to do | Rewrite the claim to match what was observed, tagged with the new run |
| **Product gap** | The app does something other than what was intended | The claim records the actual behaviour, tagged with the run. The difference goes in *Intended vs actual*, and a `suspected defect` entry goes in `open-questions.md` |
| **Harness gap** | The run could not reach the behaviour (missing seed data, an unreachable path, a login it could not pass) | No claim changes level. The run record says `blocked` with the unmet precondition, and the feature's Gotchas name it |

There is no "Failed" tag. A failure is an outcome of a run, recorded in the run record. The claim always states what the system actually does, at the best level we have evidence for.

## Intended vs actual

Each feature's `internals.md` has an **Intended vs actual** section. The map's claims elsewhere describe **actual** behaviour only. This section is where intent is compared with it.

**Sources of intent** are anything that says what was meant: docs, README, API specs (OpenAPI), ticket text, UI copy, comments, test names and test assertions, validation messages, and answers from people. Each one is cited like an anchor (a path, a URL, or `Q<n>` for an answered question).

Each row of the section:

| Behaviour | Intended | Actual | Status |
|---|---|---|---|
| Empty titles | Rejected, per `docs/api.md#notes` | Saved as `Untitled` [Verified: 2026-12-12-1] | diverges, Q9 |

- **Status** is `matches`, `diverges` or `unclear`. A row is only worth writing when the intent is stated somewhere. When it is not, there is nothing to compare.
- **Never change the actual column to match intent.** The map describes the system as it is. Fixing the code is someone else's decision, raised through the open question.
- A divergence a user can see also gets a one-line Gotcha in the feature's user file that links to the row, worded without implementation detail.
- A row answered as "the code is right, the docs are wrong" stays, with status `matches` and the question id. That is the record that the docs need a fix.

## Coverage as a confidence signal

A feature's **characterization recipes** are the bullets in its user file's `Driving it with <harness>` section. Each is a sequence of actions with an expected, observable result, which is the shape of a characterization test (WELC ch. 13). The verify skill runs them, so a recipe that passed is the proof behind a Verified claim.

Tools report three numbers for each feature, computed from the files and never stored:

- **Verified share:** sub-features whose claims are all Verified and not stale, out of all sub-features.
- **Pinned share:** sub-features with an automated test in the target repo that pins their behaviour, out of all sub-features. The test is cited in the `Pinned by` column of the entry-points table in `internals.md`, using the test anchor form. A test only counts when it asserts the behaviour the sub-feature describes. A test that merely calls the code does not count.
- **Weakest level:** the lowest level of any claim in the feature, with stale claims counted one level lower.

These are what the coverage view (`flows.md`) and the matrix colour by. A feature that is mostly Traced with no pinning tests is the legacy-code warning sign: changing it needs characterization first.

## Run records

Each live run of the verify skill writes one record, `runs/<run-id>.md`:

```yaml
---
run: 2026-12-12-1
commit: 1a2b3c4               # commit the app was built from
dirty: false                  # true if the working tree had uncommitted changes; such a run cannot verify
harness: control-notes        # the verify skill's driver
outcome: changed              # clean | changed | blocked, as in pstack's maintain loop
---
```

The body has:
- **Launch:** the command used, and what proved the app was ready (the doctor output).
- **Results:** one row per sub-feature or flow driven, with `pass`, `fail`, `blocked` or `skipped`, the entry point used, and its artifacts. A skipped entry point is reported as skipped, never as verified through a different path.
- **Triage:** for each `fail` and `blocked`, which of the three triage cases it is and what changed in the map.

**Artifacts** go in `runs/<run-id>/<feature-id>/`. Each proves the action and the resulting state (and the side effect, for a change), as pstack's proof standards require: the HTTP request and response, CLI command with stdout, stderr and exit code, ARIA snapshots, and a read-only second view of stored data.
- **Text artifacts are committed.** They are small, diffable, and let a reader check a Verified claim without running anything.
- **Binary artifacts** (screenshots, video) are ignored by the map's `.gitignore`. The results table records each one's SHA-256, so a copy kept elsewhere can be matched to the run.
- **Secrets are scrubbed** before writing: tokens, passwords and session cookies are replaced with `<redacted>`.

**Keeping runs:** a run record stays as long as any tag cites it. Once a later run has replaced every citation, the record and its folder may be deleted. Git history keeps them.

A run on a dirty working tree is recorded, but its passes cannot make a claim Verified, because no commit reproduces what was run.

## Lint rules

A map check (part of `featuremap-maintain` and CI) enforces:

1. Every claim has exactly one tag, in the forms above.
2. `[Verified: id]` names an existing run record with `dirty: false` and a `pass` for that claim's sub-feature or flow.
3. `[Traced: …]` anchors resolve at the file's `checked` commit, and none is ambiguous. A bare `[Traced]` is allowed only in a user file, and only when its sub-feature has an anchored row in `internals.md`.
4. `[Inferred: …]` has a non-empty basis.
5. `[Unknown: Q<n>]` names an entry in `open-questions.md` that is still open. An answered question means its claim must be re-tagged.
6. Every flow step has `code:` and `evidence:`, and Verified steps meet rule 2 for the flow.
7. Every *Intended vs actual* row with status `diverges` names an open question.
8. Every hand-written file has `checked:` in its front matter.

Stale claims are reported but do not fail the check. Going stale is expected as code changes, and failing on it would block every commit.

## Decisions taken here

| Question (source) | Decision |
|---|---|
| What does Verified mean now that v1 runs the app? (fm-xl0.6) | Driven live by the verify skill, at a clean commit, with proof in a committed run record |
| Can structural claims be Verified? | No. Traced is their highest level |
| What happens to inferred knowledge? (DEFRA) | Kept, with its basis |
| Per-claim or per-section tags? | Per claim. Group levels are computed as the weakest member |
| Where do `checked` and staleness live? | `checked` in front matter. Staleness is computed, never stored |
| What happens when a run fails? (pstack) | Triage into doc drift, product gap or harness gap. No "Failed" tag |
| Where do intended vs actual and divergences go? (books §3.2) | An *Intended vs actual* section in `internals.md`, plus a question for each divergence and a Gotcha when users can see it |
| How is coverage a confidence signal? (books §3.12) | Verified share, pinned-by-test share and weakest level per feature, computed by tools |
| Are run artifacts committed? | Text yes, binaries no (hash recorded), secrets scrubbed |
