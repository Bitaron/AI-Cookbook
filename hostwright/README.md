# hostwright

Set up or update a Linux server and deploy services on it **through a reviewed plan**, from Claude Code or a terminal.

You describe what a server should run in a small YAML manifest. hostwright pins every version in a lock file, shows you exactly what would change (an Ansible dry run with diffs and risk flags), waits for your approval, applies it, checks the deployment, and leaves a complete record in git.

```
/hostwright plan gpu-01      # preflight, pin versions, dry run -> runs/<id>/plan.md
/hostwright apply gpu-01     # after you approve: apply, then verify
/hostwright rollback gpu-01  # plan going back to the last good state
```

## Why

Install steps written as prose drift between runs. hostwright keeps the *wanted state* in git and lets Ansible do the work idempotently, so the same manifest gives the same server every time, and every change has a plan, an approver and a log.

- **Safe:** dry run first; risk flags for anything that could lock you out (driver, kernel, firewall), reboot, restart or remove; a firewall safety net that restores the old rules if SSH breaks; preflight refuses to apply a firewall that would block your own SSH address; nothing is removed that hostwright didn't deploy.
- **Auditable:** each run folder holds the plan, who approved it and how, every command with its output, every Ansible task with its diff, and the verify results. Secrets are censored. `auditd` on the server records changes made outside hostwright, and the next plan flags them as drift.
- **Reusable:** copy a manifest to build the next server. Versions live in the lock file; an update is a reviewed lock diff.

## Install

As a Claude Code plugin (recommended, the approval hook comes with it), or with `./install.sh`, which links the CLI and the skill and installs the pinned tooling (`ansible-core`, collections) into `~/.local/share/hostwright/`.

Needs on your machine: `python3`, `git`, SSH access to the server (a key, or a password with `sshpass` installed), and sudo there (passwordless, or `ansible_become_password` in the inventory). The server must run **Ubuntu 24.04 or 26.04 LTS**.

## Use

```bash
hostwright init infra            # an infra folder: inventory.yml, servers/, vault/, roles/, runs/
$EDITOR infra/inventory.yml infra/servers/<host>.yml
hostwright plan <host>           # read runs/<id>/plan.md
git add -A && git commit -m "plan <host>"   # real servers need the plan committed
hostwright apply <host>          # type the host name to approve
```

From Claude Code, ask in plain words ("add Postgres to web-01", "update vLLM on gpu-01") or run `/hostwright`. Claude edits the manifest, plans, shows you the risk flags, and applies only after you say yes; on a real server Claude Code also asks you to allow the apply.

The manifest format, roles and run record are documented in [skills/hostwright/reference/](skills/hostwright/reference/).

## What's in v1

| Area | Supported |
|---|---|
| OS | Ubuntu 24.04 and 26.04 LTS (26.04: sudo-rs works with the pinned ansible-core 2.22) |
| Base roles | base packages, ufw firewall (Docker-aware), auditd, Docker + Compose, Podman (Quadlet), NVIDIA driver, NVIDIA container toolkit |
| Artifacts | Hugging Face models at a pinned commit, sha256-checked |
| Services | a container image + settings (Compose or Quadlet), or your own Compose file pinned by digest |
| Checks | container up/healthy, locked image, HTTP endpoints (with auth, model listing), commands, ports, firewall from outside |

Not in v1: Kubernetes (k3s), other distros, offline hosts (images and models pushed from the control machine), and hardware or load testing, which stay the operator's job.

## Tests

```bash
<venv>/bin/python -m unittest discover -s tests -p 'test_*.py'   # no server needed
tests/vm/up.sh /tmp/hw-vm                                         # throwaway Ubuntu 26.04 VM (QEMU/KVM); HW_TEST_RELEASE=noble for 24.04
HW_TEST_WORK=/tmp/hw-vm hostwright --infra <copy of tests/infra> plan hw-test
```

The VM covers every role except the NVIDIA ones, which need real GPU hardware.
