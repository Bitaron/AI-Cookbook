---
name: hostwright
description: Set up or update a Linux server and deploy services on it through a reviewed, recorded plan (per-server manifest + lock file, Ansible dry run, approval, apply, verify). Use when the user wants to install software on a server (Docker, Podman, NVIDIA driver, firewall, a model, a container service), deploy or update a service, roll back a deployment, adopt an existing server, or runs /hostwright. Not for creating cloud VMs or for local-machine setup.
argument-hint: "<adopt|plan|apply|resume|verify|update|rollback|status> <host>"
allowed-tools: Bash(hostwright plan *), Bash(hostwright validate *), Bash(hostwright verify *), Bash(hostwright status *), Bash(hostwright adopt *), Bash(hostwright update *), Bash(*/bin/hostwright plan *), Bash(*/bin/hostwright validate *), Bash(*/bin/hostwright verify *), Bash(*/bin/hostwright status *), Bash(*/bin/hostwright adopt *), Bash(*/bin/hostwright update *), Bash(git status *), Bash(git diff *), Bash(git log *), Read, Edit
---

# /hostwright

hostwright changes servers only through a plan that a person approved. The server's wanted state lives in git (`servers/<host>.yml` + `servers/<host>.lock.yml`); Ansible roles do the work; every run leaves a record in `runs/`.

**CLI.** If loaded from a plugin, run `${CLAUDE_PLUGIN_ROOT}/bin/hostwright` with the path written out; otherwise `hostwright`. Run it as one plain command (no `&&`, pipes or `;`). First use on a machine: `hostwright setup`.

**Infra folder.** The CLI finds it from `--infra PATH`, `$HOSTWRIGHT_INFRA`, `./infra`, or the nearest parent holding `inventory.yml` and `servers/`. Read its README or CLAUDE.md for team rules (ticketing, who commits).

## Hard rules

1. **Never change a managed server by hand.** No `ssh host sudo ...`, no raw `ansible-playbook`. If something is wrong, fix the manifest, a role or the vault in git, then plan again. The hook blocks raw Ansible and asks before SSH to inventory hosts.
2. **Never apply without a fresh plan the user has seen.** Show the plan summary (changes count, risk flags, version changes) and wait for an explicit yes in the conversation. Then run `hostwright apply <host> --approve`; on a non-throwaway host Claude Code will also ask the user to allow it. Don't argue the user into approving.
3. **Never mark a host `throwaway: true` yourself.** Only the user decides that.
4. **No unpinned images, no `latest`.** Manifests name tags; the lock pins digests. Bring-your-own Compose files must already pin digests.
5. **Secrets only in `vault/<host>.yml`** (Ansible Vault), referenced as `vault:<key>`. Never print, commit or paste a secret value. Never run `ansible-vault view/edit/decrypt`; ask the user to edit the vault.
6. **A change the plan didn't show is a new plan, not a follow-up.** If apply output, a log or the server shows something the approved plan did not name (another kernel, an extra package, a reboot), stop. Tell the user plainly that it was unplanned, what it was, and what it puts at risk; don't fold it into "the next step needs approval". Never ask to approve a reboot onto a kernel the plan didn't name; plan again so the change is reviewed.
7. **Only the tool's job.** hostwright verifies that the deployment happened (services up, health endpoints, firewall, driver). Burn-in, benchmarks, load and model-quality tests are the user's job; don't add them to manifests.

## Workflow

1. **Understand the ask.** Which host, what should change. For a server hostwright has never managed, run `hostwright adopt <host>` (read-only) and decide with the user what hostwright should own. hostwright never removes what it didn't deploy.
2. **Edit the manifest.** Change `servers/<host>.yml` only as far as the ask needs. Schema and examples: [reference/manifest.md](reference/manifest.md). A new piece of software with no role yet: stop and follow [reference/new-role.md](reference/new-role.md) as a separate change; never improvise install steps inside a deploy.
3. **Plan.** `hostwright plan <host>` runs preflight, resolves versions into the lock, runs `--check --diff`, and writes `runs/<id>/plan.md`. If preflight fails, report its message; don't work around it.
4. **Show the plan.** Read `plan.md` and tell the user: number of changes, the **Kernel** line (old -> new, or no change), every risk flag ([reference/risk.md](reference/risk.md)), version changes, drift warnings, possible human steps. Quote the lines that matter; don't paste the whole file.
5. **Commit the plan** (non-throwaway hosts; apply refuses otherwise): manifest, lock and the run folder. Follow the infra repo's git rules; if they reserve commits for the user, give the exact command.
6. **Apply after an explicit yes.** `hostwright apply <host> --approve`. It applies, then verifies.
   - **Paused (exit 3):** a human step (e.g. Secure Boot key enrolment). Relay `human-step.md` verbatim; after the user confirms it's done, run `hostwright resume <host> --approve`.
   - **Failed at a kernel check** (`kernel-guard`, "changes no kernel beyond the planned one", "the approved plan named"): the host was not rebooted. Report the message; it names the unplanned or incomplete kernel. Plan again; never remove kernels or reboot by hand.
   - **Failed:** report where (`result.json`, `apply.log`). Propose a fix in git plus a new plan, or `hostwright rollback <host>` (which restores the last good manifest + lock and plans; apply still needs approval).
   - **Verify failed:** show the FAIL lines from `verify.txt` and propose rollback or a fix.
7. **Record.** Commit the run folder (`runs/<id>/`). Report: what changed, verify result, the record path.

Other verbs: `hostwright verify <host>` (checks only), `hostwright update <host>` (re-resolve every version; the lock diff is the update to review), `hostwright status <host>` (recent runs), `hostwright validate <host>` (manifest only). Full list and exit codes: [reference/cli.md](reference/cli.md).
