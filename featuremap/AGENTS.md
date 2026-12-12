# featureMap: Agent Instructions

This is the single source of instructions for every coding agent (Claude Code, Codex, Cursor, OpenCode and others). `CLAUDE.md` only points here. Put new instructions in this file, not there.

## What this project is

featureMap is a skill/plugin (Claude Code first, other harnesses later) that builds and maintains a **feature map** of a software system. The map is for both humans and agents. For each feature it records:

- **Manual:** what the feature does, who uses it (humans, other services, or both), and how to reach it. It should answer questions the way a user manual does.
- **Usage flow:** the order of calls, the inputs each step needs and which earlier outputs feed it, and success criteria. The model is OpenAPI's Arazzo workflow spec.
- **Dependencies:** data that must exist first, and the other features and services it relies on.
- **Technical deep dive:** the code path from entry point to handlers to data and side effects (an effect sketch), plus interception and pinch points, seams, config and flags.
- **Evidence:** every claim is tagged Verified, Traced (cites a code anchor such as `path#Class.method`), Inferred, or Unknown. Each entry records the commit it was last checked against. The source code is the source of truth: the map describes what the code does, is changed whenever the code changes, and never judges the code against docs or intent.

It must work on **legacy** code, where we assume nobody is left to ask, and on **greenfield** code, where the map is kept current as features are added. Inspirations are pstack's feature map, Feathers's *Working Effectively with Legacy Code*, and Fowler's *Refactoring*.

## Where things are

- **Monorepo.** This folder is `featuremap/` in [Bitaron/AI-Cookbook](https://github.com/Bitaron/AI-Cookbook). Each project there is a self-contained Claude Code plugin in its own top-level folder (`.claude-plugin/plugin.json`, `README.md`, `CLAUDE.md`, `skills/<name>/SKILL.md`). Keep every featureMap file inside `featuremap/`. When the project's one-line description changes, update its row in the root `README.md`. Work happens on a feature branch and merges through a PR.

- `docs/spec/`: the map format spec. `map-layout.md` says which files a map has and what goes in each; `evidence.md` says how claims are tagged, dated and verified. Every skill points at these instead of restating them.
- `docs/research/`: research notes. Read `prior-art.md` and `books-refactoring-and-legacy-code.md` before design work.
- **Reference skill repos:** [pstack-claude](https://github.com/michael-denyer/pstack-claude), [mattpocock/skills](https://github.com/mattpocock/skills) and [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills).
  - Read them from a local snapshot outside this repo. Run `bd memories sources` for its path on this machine.
  - Before research that relies on them, update the snapshot to latest: fresh shallow clone, archive the old copy, update its `SOURCES.md`.
  - The pstack feature map reference is in `plugins/pstack/skills/{create,maintain}-verification-skill/`.

## Conventions

- **Task tracking is beads (`bd`) only.** See the beads section below. Work is grouped under epics prefixed `fm-`.
- **Write skills for agents.** Follow mattpocock `writing-for-agents`. A SKILL.md is read cold, mid-task, by an agent that has never seen the target repo.
- **Keep the map in portable formats.** Map output is plain Markdown with YAML frontmatter and Mermaid diagrams, stored in the *target* repo (default `docs/feature-map/`), not under `.claude/`.
- **Skills follow the Agent Skills format** so they port across harnesses. Only hooks get adapters for each harness.
- **The target's source code is the map's source of truth.** The map is changed to match the code, never the reverse, and it never labels the code wrong. Docs, comments, tickets and people's answers are leads, not evidence. Details: `docs/spec/evidence.md`.
- **featureMap never edits the target's product code.** It edits its own map, and files suggested refactorings as issues.
- **Cite sources** in research notes, and mark which points were checked against a source and which come from memory.
- **Finish every task by committing, merging and syncing code and beads.** No need to ask first. In order:
  1. Commit the work on its task branch (e.g. `featuremap-<topic>-<bead>`), with the bead id in the message.
  2. Merge the task branch into `featuremap` (`git merge --no-ff`). Then push `featuremap` to `origin`, and delete the merged task branch and its worktree.
  3. Sync beads: `bd dolt commit`, then `bd dolt pull`, then `bd dolt push`. Run `bd` from the checkout that holds `featuremap/.beads`; a worktree without it needs `BEADS_DIR` set to that folder.
  4. Report the merge commit and the beads push result.

  Never push to `main`, force-push or rewrite pushed history. `featuremap` reaches `main` only through a PR the user merges. On a merge conflict, a failed push or a failed beads pull, stop and report the exact command and error rather than forcing it.

## Non-interactive shell commands

Use `cp -f`, `mv -f`, `rm -f` / `rm -rf`, `ssh -o BatchMode=yes`, `apt-get -y` and `HOMEBREW_NO_AUTO_UPDATE=1`, so nothing hangs on a prompt.

<!-- BEGIN BEADS INTEGRATION v:1 profile:minimal hash:6cd5cc61 -->
## Beads Issue Tracker

This project uses **bd (beads)** for issue tracking. Run `bd prime` to see full workflow context and commands.

### Quick Reference

```bash
bd ready              # Find available work
bd show <id>          # View issue details
bd update <id> --claim  # Claim work
bd close <id>         # Complete work
```

### Rules

- Use `bd` for ALL task tracking — do NOT use TodoWrite, TaskCreate, or markdown TODO lists
- Run `bd prime` for detailed command reference and session close protocol
- Use `bd remember` for persistent knowledge — do NOT use MEMORY.md files

**Architecture in one line:** issues live in a local Dolt DB; sync uses `refs/dolt/data` on your git remote; `.beads/issues.jsonl` is a passive export. See https://github.com/gastownhall/beads/blob/main/docs/SYNC_CONCEPTS.md for details and anti-patterns.

## Agent Context Profiles

**This repo opts into Team-maintainer.** Agents commit, merge into `featuremap`, push, and sync beads at the end of each task, as set out under Conventions.

The managed Beads block is task-tracking guidance, not permission to override repository, user, or orchestrator instructions.

- **Conservative (default)**: Use `bd` for task tracking. Do not run git commits, git pushes, or Dolt remote sync unless explicitly asked. At handoff, report changed files, validation, and suggested next commands.
- **Minimal**: Keep tool instruction files as pointers to `bd prime`; use the same conservative git policy unless active instructions say otherwise.
- **Team-maintainer**: Only when the repository explicitly opts in, agents may close beads, run quality gates, commit, and push as part of session close. A current "do not commit" or "do not push" instruction still wins.

## Session Completion

This protocol applies when ending a Beads implementation workflow. It is subordinate to explicit user, repository, and orchestrator instructions.

1. **File issues for remaining work** - Create beads for anything that needs follow-up
2. **Run quality gates** (if code changed) - Tests, linters, builds
3. **Update issue status** - Close finished work, update in-progress items
4. **Handle git/sync by active profile**:
   ```bash
   # Conservative/minimal/default: report status and proposed commands; wait for approval.
   git status

   # Team-maintainer opt-in only, unless current instructions forbid it:
   git pull --rebase
   git push
   git status
   ```
5. **Hand off** - Summarize changes, validation, issue status, and any blocked sync/commit/push step

**Critical rules:**
- Explicit user or orchestrator instructions override this Beads block.
- Do not commit or push without clear authority from the active profile or the current user request.
- If a required sync or push is blocked, stop and report the exact command and error.
<!-- END BEADS INTEGRATION -->

<!-- BEGIN BEADS CODEX SETUP: generated by bd setup codex -->
## Beads Issue Tracker

Use Beads (`bd`) for durable task tracking in repositories that include it. Use the `beads` skill at `.agents/skills/beads/SKILL.md` (project install) or `~/.agents/skills/beads/SKILL.md` (global install) for Beads workflow guidance, then use the `bd` CLI for issue operations.

### Quick Reference

```bash
bd ready                # Find available work
bd show <id>            # View issue details
bd update <id> --claim  # Claim work
bd close <id>           # Complete work
bd prime                # Refresh Beads context
```

### Rules

- Use `bd` for all task tracking; do not create markdown TODO lists.
- Run `bd prime` when Beads context is missing or stale. Codex 0.129.0+ can load Beads context automatically through native hooks; use `/hooks` to inspect or toggle them.
- Keep persistent project memory in Beads via `bd remember`; do not create ad hoc memory files.

**Architecture in one line:** issues live in a local Dolt DB; sync uses `refs/dolt/data` on your git remote; `.beads/issues.jsonl` is a passive export. See https://github.com/gastownhall/beads/blob/main/docs/SYNC_CONCEPTS.md for details and anti-patterns.
<!-- END BEADS CODEX SETUP -->
