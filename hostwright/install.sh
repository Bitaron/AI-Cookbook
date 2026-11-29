#!/usr/bin/env bash
# Installs hostwright for the current user without the plugin system: CLI on PATH, /hostwright skill, pinned tooling.
#   ./install.sh              install
#   ./install.sh --uninstall  remove the CLI link and skill link (infra folders and run records are untouched)
# The approval hook only runs when hostwright is installed as a Claude Code plugin (hooks/hooks.json),
# or when you add hooks/approval-gate.py as a PreToolUse Bash hook in your own settings.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BIN_DIR="${HOME}/.local/bin"
SKILL_DIR="${HOME}/.claude/skills/hostwright"

if [[ "${1:-}" == "--uninstall" ]]; then
  rm -f "${BIN_DIR}/hostwright"
  [[ -L "${SKILL_DIR}" ]] && rm -f "${SKILL_DIR}"
  echo "hostwright uninstalled. The tooling venv stays in ~/.local/share/hostwright (delete it by hand if you want)."
  exit 0
fi

command -v python3 >/dev/null || { echo "hostwright needs python3" >&2; exit 1; }
command -v git >/dev/null || { echo "hostwright needs git" >&2; exit 1; }
mkdir -p "${BIN_DIR}" "$(dirname "${SKILL_DIR}")"
ln -sfn "${ROOT}/bin/hostwright" "${BIN_DIR}/hostwright"
if [[ -e "${SKILL_DIR}" && ! -L "${SKILL_DIR}" ]]; then
  echo "warning: ${SKILL_DIR} exists and isn't a symlink; leaving it alone." >&2
else
  ln -sfn "${ROOT}/skills/hostwright" "${SKILL_DIR}"
fi
"${ROOT}/bin/hostwright" setup
echo "Installed: ${BIN_DIR}/hostwright and the /hostwright skill."
case ":${PATH}:" in *":${BIN_DIR}:"*) ;; *) echo "Add ${BIN_DIR} to your PATH to use 'hostwright' from any terminal.";; esac
echo "To enforce approvals in Claude Code without the plugin, add this PreToolUse hook (matcher Bash):"
echo "  python3 -I ${ROOT}/hooks/approval-gate.py"
