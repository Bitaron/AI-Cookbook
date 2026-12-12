# Spike: the beads mapping on a throwaway map

Ticket `sv-pqg.6`, run 2026-12-12 against `bd` 1.3.4 in a scratch repo (deleted afterwards). The throwaway map had one map epic, two floors (Foundation and Floor 2), five decisions, one build ticket, a round task with a human gate and one supersede.

> Since `sv-pqg.5` (2026-12-12), beads is one tracker adapter among others: you supply the tracker. These findings are the beads adapter's rules.

## Verdict

The mapping holds, with four corrections. None of them needs a beads change: each is a flag or a few extra calls surveyor makes itself.

| # | README assumed | What beads does | surveyor must |
|---|---|---|---|
| 1 | Children carry only the labels given | `--parent` **inherits the parent's labels**: a decision under a floor got `survey:map` and `survey:floor` | pass `--no-inherit-labels` on every child it creates |
| 2 | `bd defer <floor>` keeps upper floors out of `bd ready` | deferring an epic **does not hide its children** | chain floors with `bd dep <floor-n> --blocks <floor-n+1>`; a blocked parent hides all its children, and they reappear when the lower floor's epic closes. (Deferring each child also works, but it takes one call per ticket.) |
| 3 | `bd supersede` flags everything built on the old decision | it closes the old decision and links the replacement; **dependents still point at the closed one**, so a build ticket would become ready on a replaced decision | after `supersede`, run `bd dep list <old> --direction up --json`. For each dependent of type `blocks`, add `bd dep <new> --blocks <id>` and label it `needs-revision` |
| 4 | Build queue is `bd ready --parent <floor> --label ready-for-agent` | correct, but a ticket under revision would show once unblocked | add `--exclude-label needs-revision` |

## Confirmed as assumed

- `decision` is a built-in type; no `types.custom` config is needed.
- `bd ready --parent <id>` is **recursive**: `--parent <map>` returns decisions on every floor.
- Frontier: `bd ready --parent <floor> --type decision --unassigned` returns open, unblocked, unclaimed decisions; a decision blocked by another stays out.
- `bd ready ... --claim` claims atomically and takes the ticket off the unassigned frontier.
- A build ticket with `--deps <decision>,...` stays out of the queue until every decision closes.
- **Human gate:** `bd gate create --type human --blocks <round-task>` blocks the round's reconcile task. The gate itself never appears in `bd ready`. `bd -C <repo> gate resolve <gate> --reason ...` from another directory (as the viewer's server would on *Submit round*) unblocks it at once.
- `bd close <id> --reason ... --suggest-next` prints the newly unblocked tickets, which is the input for the next round.
- `--deps discovered-from:<id>` records provenance without blocking.

## JSON for the viewer

- `bd list --all --json`: a flat array; each issue has `id, title, status, priority, issue_type, labels, parent, dependencies[] (with dependency_type), dependency_count, dependent_count, comment_count` and, **only when set**, `description, acceptance_criteria, assignee, close_reason, closed_at, started_at`. The viewer must treat missing fields as empty. One call gives the whole map.
- `bd graph <map> --json`: `{issues, layout, root, schema_version}`, a precomputed layering the map page can use directly.
- `bd gate list --all --json`: gates carry `await_type, close_reason, status`. Gates are not parented to the floor; find a round's gate through the round task's dependencies.
- Each issue carries `owner` (the git email). This is fine locally, but strip it before anything leaves the machine.

## Side notes

- A fresh `bd init` sets `metrics.disabled = false` with an external endpoint (`gastownhall-eventsapi.com`). surveyor's install should set `bd config set metrics.disabled true`, or at least say so.
- Writes from another directory warn until `git config beads.role maintainer|contributor` is set.
- `bd init` also installs Codex, Cursor and agent-skill integrations; `--quiet` doesn't stop it.
