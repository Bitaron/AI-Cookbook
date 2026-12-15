# Tracker adapter contract

Ticket `sv-pqg.23`. surveyor works with any issue tracker you supply (decision `sv-pqg.5`). This doc says what an adapter must do, how a map is stored in any tracker, the map JSON the viewer reads, and how you name your tracker.

## Principle: a small core, surveyor computes the rest

Trackers differ most in the features surveyor needs most: dependencies, ready queues, gates, atomic claims. So the contract asks every tracker only for the basics. surveyor computes the frontier, the build queue, hidden floors, supersede rewiring and round waits itself, from one read of the whole map. An adapter may use a native feature as a speedup (beads' `bd ready --claim`), but surveyor must never need one.

## Core operations

Every adapter implements these eight, and nothing else is required:

| operation | input | output |
|---|---|---|
| `create` | title, body, labels, parent (optional) | the new item's id and URL |
| `update` | id, plus any of title, body, labels | — |
| `close` | id, reason | — |
| `reopen` | id | — |
| `comment` | id, text | — |
| `link` | from id, to id, kind (`blocks` or `discovered-from`) | — |
| `unlink` | from id, to id, kind | — |
| `read_map` | map id | the map JSON below |

When a tracker has no native parent or link, the adapter stores it in the surveyor block (below) and reads it back from there. Labels are always written exactly as given: children never inherit their parent's labels (in beads, `--no-inherit-labels`).

### Optional speedups

| capability | used for | without it |
|---|---|---|
| `claim` (atomic) | two dive sessions picking the same ticket | surveyor assigns, then re-reads and backs off if someone else got there first |
| `ready_query` | the frontier on very large maps | computed from `read_map` |
| `gate` | waiting for *Submit round* | a round file in `.surveyor/rounds/` |

## How a map is stored

Every item surveyor writes carries:

- **Labels:** `survey:map`, `survey:floor`, `survey:decision` or `survey:build`; the decision kind `survey:grilling | prototype | research | task`; and the state labels `tentative`, `load-bearing`, `ready-for-agent`, `needs-revision` and `out-of-scope`. A tracker with types (beads `decision`, `epic`) gets those too, but surveyor reads the labels.
- **A surveyor block** at the end of the body, a fenced code block that people can read and surveyor can parse:

  ````
  ```surveyor
  v: 1
  floor: sv-12
  door: two-way
  confidence: Likely
  options:
    - Postgres
    - SQLite
  rec: 0
  if_wrong: Data written in SQLite-only types must be migrated.
  undo: a migration; cheap before launch
  blocks: [sv-15]          # only when the tracker has no native links
  parent: sv-10            # only when the tracker has no native parents
  ```
  ````

  The question is the title. Why it's the recommendation is the prose above the block. Everything else on the assumption card lives in the block; [card-format.md](card-format.md) defines its fields and syntax.

The block's `v` field is the format version, so later versions can still read older maps.

## Map JSON (what `read_map` returns)

```json
{
  "v": 1,
  "tracker": "beads",
  "map":    { "id": "sv-10", "title": "...", "destination": "...", "url": "..." },
  "floors": [{ "id": "sv-11", "title": "Foundation", "order": 0, "status": "open",
               "exit_criteria": "...", "fog": "..." }],
  "items":  [{ "id": "sv-14", "role": "decision", "floor": "sv-11", "title": "...",
               "body": "...", "status": "open|closed", "close_reason": "",
               "labels": [], "assignee": "", "url": "...",
               "blocks": ["sv-15"], "discovered_from": [], "card": { "door": "two-way", "...": "..." } }]
}
```

Every field is always present; an empty value is `""` or `[]`. The adapter strips personal fields, such as owner emails, before returning the map. The viewer and the skills read only this shape, never a tracker's own JSON.

## How you name your tracker

- **At chart time.** `/survey chart` asks once: *Which tracker holds this map?* It offers the trackers it detects (a `.beads/` folder → beads; a GitHub remote with `gh` signed in → GitHub Issues).
- **Stored in `.surveyor/config.json`** in the project, committed with the code so every agent uses the same tracker: `{ "tracker": "github", "options": { "repo": "owner/name" } }`. Each map records its tracker in its map JSON too, so one project can hold maps in different trackers.
- **Credentials** come from the tracker's own CLI (`bd`, `gh`, `linear`), never from surveyor's config.

## Adapters that ship first

1. **beads**: native parents, links, ready queue, claim and gates; the rules from [the spike](research/beads-spike.md).
2. **GitHub Issues** through `gh`: labels; sub-issues as parents; links in the surveyor block. No atomic claim and no gate, so surveyor uses the fallbacks.

Linear and Jira come later, each as one more doc in `skills/surveyor/trackers/`.

## Status

Locked 2026-12-12 by the human: core operations with surveyor computing the rest, the card as a block in the issue body, and beads plus GitHub Issues as the first adapters. The `.surveyor/config.json` shape and the chart-time question are tentative: cheap to change.
