# CLI reference

| Command | Changes the server? | Notes |
|---|---|---|
| `hostwright setup` | no | installs pinned ansible-core + collections into `~/.local/share/hostwright/venv-<version>` |
| `hostwright init <dir>` | no | creates an infra folder from the template |
| `hostwright validate <host>` | no | schema + cross-checks of the manifest |
| `hostwright adopt <host>` | no | read-only snapshot into `servers/<host>.facts.yml` |
| `hostwright plan <host> [--no-resolve]` | no | preflight, lock (new/changed references only), `--check --diff`, `runs/<id>/plan.md` |
| `hostwright update <host>` | no | like plan, re-resolves every version |
| `hostwright apply <host> [--approve] [--run ID]` | **yes** | latest plan only if still current (plan hash) and committed (non-throwaway); then verify |
| `hostwright resume <host> [--approve]` | **yes** | continues a plan paused at a human step |
| `hostwright verify <host>` | no | fast checks; `runs/<id>-verify-<host>/verify.txt` |
| `hostwright rollback <host>` | no (plans) | restores manifest + lock of the last good apply that differs, then plans |
| `hostwright status <host>` | no | recent runs and their results |

Global: `--infra PATH`. Exit codes: 0 ok, 1 failed (dry run, apply or verify), 2 usage/precondition error, 3 paused at a human step.

## Run record (`runs/<YYYYMMDD-HHMMSS>-<host>/`)

| File | Content |
|---|---|
| `plan.md`, `plan.json` | what would change, risk flags, versions, plan hash; never edited after commit |
| `approval.json` | who approved, when, how (terminal confirmation or Claude Code permission prompt) |
| `commands.log` | every command hostwright ran, with start/end time, exit code and output (long output trimmed) |
| `preflight.json` | server facts |
| `vars.json` | the exact inputs given to Ansible (no secrets) |
| `check.log`, `check-tasks.jsonl` | dry run, human-readable and per task |
| `apply.log`, `apply-tasks.jsonl` | apply: every task with module, arguments, changed/failed, diff, command and output; no_log tasks censored |
| `verify.log`, `verify.txt` | each check PASS/FAIL/WARN |
| `manifest.yml`, `lock.yml`, `*.applied.yml` | what was planned/applied (used by rollback) |
| `result.json` | success, failed (where), verify failed, or paused |
| `human-step.md` | instructions when paused |

On the server, `/etc/hostwright/state.json` records the last applied run, commit, plan hash, images, model commits and package versions. auditd logs carry keys `hostwright-*`.

## Vault

`vault/<host>.yml`, encrypted with `ansible-vault create vault/<host>.yml` (the user does this), holding a `vault:` map:

```yaml
vault:
  vllm_api_key: "..."
```

The password comes from `vault_password_file` in `hostwright.yml` (a file outside the repo, mode 600), `$ANSIBLE_VAULT_PASSWORD_FILE`, or a terminal prompt.
