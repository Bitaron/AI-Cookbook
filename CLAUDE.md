# Project Instructions for AI Agents

This file provides instructions and context for AI coding agents working on this project.

## Repository layout

- One top-level folder per project (`learn/`, `hostwright/`, `surveyor/`). Each project has its own `README.md`, `CLAUDE.md` (project notes, build and test commands), `.claude-plugin/plugin.json`, `skills/`, and `install.sh`.
- Build and test commands live in each project's own `CLAUDE.md`.
- Add every new project to the table in the root `README.md`.
- `surveyor/` tracks its work in beads (prefix `sv`). The database is shared with featuremap through origin's `refs/dolt/data`, so filter by label: `bd list -l project:surveyor`. The database lives in the repo-root `.beads/`, so `bd` works from any folder or worktree; surveyor's agent instructions are in `surveyor/AGENTS.md`.
