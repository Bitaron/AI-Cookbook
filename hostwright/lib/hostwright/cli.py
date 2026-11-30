"""hostwright command line: adopt, plan, apply, resume, verify, rollback, update, status, init, setup."""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from .util import (ROOT, VERSION, HostwrightError, Recorder, find_infra, git, git_dirty, git_identity,
                   now_iso, run_id, sha256_bytes, sha256_file, sha256_tree, write_json)

HUMAN_STEP = "HOSTWRIGHT_HUMAN_STEP"
RISK_LABELS = {
    "risk_lockout": "⚠ RISK: lockout over SSH (driver, kernel, network or firewall change)",
    "risk_reboot": "⚠ RISK: the host reboots",
    "risk_remove": "⚠ REMOVE: something hostwright deployed is removed",
    "risk_restart": "service restart (brief downtime)",
}


# --------------------------------------------------------------------------- tooling

def venv_dir() -> Path:
    return Path(os.environ.get("HOSTWRIGHT_VENV") or Path.home() / ".local/share/hostwright" / f"venv-{VERSION}")


def cmd_setup(args) -> int:
    venv = venv_dir()
    rec = Recorder(None)
    if shutil.which("uv"):
        # ansible-core 2.18 runs on Python 3.11-3.13; prefer the newest one installed.
        for py in ("3.13", "3.12", "3.11"):
            if rec.run(["uv", "venv", "-q", "--allow-existing", "--python", py, str(venv)], stream=False).returncode == 0:
                break
        else:
            raise HostwrightError("hostwright needs Python 3.11, 3.12 or 3.13 (uv python install 3.13)")
        rec.run(["uv", "pip", "install", "-q", "--python", str(venv / "bin/python"), "-r", str(ROOT / "requirements.txt")], check=True)
    else:
        rec.run([sys.executable, "-m", "venv", str(venv)], check=True)
        rec.run([str(venv / "bin/pip"), "install", "-q", "-r", str(ROOT / "requirements.txt")], check=True)
    rec.run([str(venv / "bin/ansible-galaxy"), "collection", "install", "-r", str(ROOT / "requirements.yml"),
             "-p", str(venv / "collections")], check=True)
    print(f"hostwright {VERSION}: tooling installed in {venv}")
    return 0


def ansible_bin(name: str) -> str:
    p = venv_dir() / "bin" / name
    if not p.exists():
        raise HostwrightError("tooling not installed. Run: hostwright setup")
    return str(p)


# --------------------------------------------------------------------------- infra + manifest

def yaml_load(path: Path):
    import yaml
    with open(path) as f:
        return yaml.safe_load(f) or {}


def yaml_dump(data) -> str:
    import yaml
    return yaml.safe_dump(data, sort_keys=False, width=120)


class Infra:
    def __init__(self, path: Path):
        self.path = path
        cfg = path / "hostwright.yml"
        self.config = yaml_load(cfg) if cfg.exists() else {}

    def manifest_path(self, host: str) -> Path:
        return self.path / "servers" / f"{host}.yml"

    def lock_path(self, host: str) -> Path:
        return self.path / "servers" / f"{host}.lock.yml"

    def vault_path(self, host: str) -> Path:
        return self.path / "vault" / f"{host}.yml"

    def runs(self, host: str) -> list[Path]:
        d = self.path / "runs"
        return sorted(p for p in d.glob(f"*-{host}") if p.is_dir()) if d.exists() else []

    def rel(self, p: Path) -> str:
        return str(p.relative_to(self.path))


def role_dirs(infra: Infra) -> list[Path]:
    return [infra.path / "roles", ROOT / "roles"]


def base_items(manifest: dict) -> list[tuple[str, dict]]:
    out = []
    for item in manifest.get("base") or []:
        if isinstance(item, str):
            out.append((item, {}))
        else:
            (name, vars_), = item.items()
            out.append((name, vars_ or {}))
    return out


def load_manifest(infra: Infra, host: str) -> dict:
    path = infra.manifest_path(host)
    if not path.exists():
        raise HostwrightError(f"no manifest: {infra.rel(path)}")
    m = yaml_load(path)
    errors: list[str] = []
    try:
        import jsonschema
        schema = json.loads((ROOT / "schema/manifest.schema.json").read_text())
        for e in sorted(jsonschema.Draft202012Validator(schema).iter_errors(m), key=lambda e: list(e.path)):
            loc = "/".join(str(x) for x in e.path) or "(top)"
            errors.append(f"{loc}: {e.message}")
    except ImportError:
        pass
    if m.get("host") != host:
        errors.append(f"host: is '{m.get('host')}', but the file is {host}.yml")
    arts = set((m.get("artifacts") or {}).keys())
    for sname, svc in (m.get("services") or {}).items():
        for mnt in svc.get("mounts") or []:
            if "artifact" in mnt and mnt["artifact"] not in arts:
                errors.append(f"services/{sname}/mounts: unknown artifact '{mnt['artifact']}'")
        if svc.get("compose_file") and m.get("runtime") != "docker":
            errors.append(f"services/{sname}: compose_file needs runtime: docker")
        if svc.get("compose_file") and not (infra.path / svc["compose_file"]).exists():
            errors.append(f"services/{sname}: compose_file not found: {svc['compose_file']}")
        if svc.get("gpus") and m.get("runtime") == "docker" and "nvidia-container-toolkit" not in [n for n, _ in base_items(m)]:
            errors.append(f"services/{sname}: gpus needs 'nvidia-container-toolkit' in base")
    import ipaddress
    for name, vars_ in base_items(m):
        if name == "ufw":
            for rule in (vars_ or {}).get("allow") or []:
                for src in rule.get("from") or []:
                    try:
                        if str(src) != "any":
                            ipaddress.ip_network(str(src), strict=False)
                    except ValueError:
                        errors.append(f"base/ufw/allow: '{src}' is not an address range (CIDR), e.g. 10.10.0.0/16")
    for name, _ in base_items(m):
        if not any((d / name).is_dir() for d in role_dirs(infra)):
            errors.append(f"base: no role named '{name}' (looked in infra/roles and the plugin's roles)")
    if errors:
        raise HostwrightError(f"{infra.rel(path)} is invalid:\n  - " + "\n  - ".join(errors))
    return m


def check_byo_compose(infra: Infra, manifest: dict) -> None:
    import yaml
    for sname, svc in (manifest.get("services") or {}).items():
        if not svc.get("compose_file"):
            continue
        doc = yaml.safe_load((infra.path / svc["compose_file"]).read_text()) or {}
        bad = [f"{k}: {v.get('image')}" for k, v in (doc.get("services") or {}).items()
               if "@sha256:" not in str(v.get("image", ""))]
        if bad:
            raise HostwrightError(f"services/{sname}: {svc['compose_file']} has images not pinned by digest:\n  - " + "\n  - ".join(bad))


def inventory_host(infra: Infra, host: str) -> dict:
    r = subprocess.run([ansible_bin("ansible-inventory"), "-i", str(infra.path / "inventory.yml"), "--host", host],
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise HostwrightError(f"host '{host}' is not in inventory.yml: {r.stderr.strip()}")
    return json.loads(r.stdout)


def committed_throwaway(infra: Infra, host: str, manifest: dict) -> bool:
    """A host counts as throwaway only if both the working copy and the committed manifest (HEAD) say so,
    so flipping the flag needs a commit that the team's git rules govern."""
    if not manifest.get("throwaway"):
        return False
    import yaml
    r = subprocess.run(["git", "-C", str(infra.path), "show", f"HEAD:./{infra.rel(infra.manifest_path(host))}"],
                       capture_output=True, text=True)
    if r.returncode != 0:
        return False
    return bool((yaml.safe_load(r.stdout) or {}).get("throwaway"))


def plan_hash(infra: Infra, host: str) -> str:
    parts = [
        sha256_file(infra.manifest_path(host)),
        sha256_file(infra.lock_path(host)),
        sha256_file(infra.path / "inventory.yml"),
        sha256_file(infra.vault_path(host)),
        sha256_file(infra.path / "hostwright.yml"),
        sha256_tree(infra.path / "roles"),
        sha256_tree(ROOT / "roles"),
        sha256_tree(ROOT / "ansible"),
        VERSION,
    ]
    for svc in (yaml_load(infra.manifest_path(host)).get("services") or {}).values():
        if svc.get("compose_file"):
            parts.append(sha256_file(infra.path / svc["compose_file"]))
    return sha256_bytes("\n".join(parts).encode())


# --------------------------------------------------------------------------- ansible runs

def vault_args(infra: Infra, host: str) -> list[str]:
    vp = infra.vault_path(host)
    if not vp.exists():
        return []
    args = ["-e", f"@{vp}"]
    pw = os.environ.get("ANSIBLE_VAULT_PASSWORD_FILE") or infra.config.get("vault_password_file")
    if pw:
        args += ["--vault-password-file", os.path.expanduser(pw)]
    elif sys.stdin.isatty():
        args += ["--ask-vault-pass"]
    else:
        raise HostwrightError("vault/%s.yml is encrypted but no password source is set. Put "
                              "vault_password_file: ~/.config/hostwright/vault-pass in hostwright.yml "
                              "(or set ANSIBLE_VAULT_PASSWORD_FILE)." % host)
    return args


def ansible_env(infra: Infra, run_dir: Path, tasks_file: str, log_file: str) -> dict:
    return {
        "ANSIBLE_CONFIG": str(ROOT / "ansible/ansible.cfg"),
        "ANSIBLE_ROLES_PATH": os.pathsep.join(str(d) for d in role_dirs(infra)),
        "ANSIBLE_COLLECTIONS_PATH": str(venv_dir() / "collections"),
        "ANSIBLE_CALLBACK_PLUGINS": str(ROOT / "ansible/callback_plugins"),
        "ANSIBLE_FILTER_PLUGINS": str(ROOT / "ansible/filter_plugins"),
        "ANSIBLE_TEST_PLUGINS": str(ROOT / "ansible/test_plugins"),
        "ANSIBLE_CALLBACKS_ENABLED": "hostwright_record",
        "ANSIBLE_LOG_PATH": str(run_dir / log_file),
        "HOSTWRIGHT_TASKS_FILE": str(run_dir / tasks_file),
        "ANSIBLE_FORCE_COLOR": "0",
        "ANSIBLE_NOCOLOR": "1",
        "PATH": f"{venv_dir() / 'bin'}{os.pathsep}{os.environ.get('PATH', '')}",
    }


def write_vars(infra: Infra, host: str, run_dir: Path, manifest: dict, lock: dict, extra: dict | None = None) -> Path:
    data = {"hostwright": {
        "host": host, "manifest": manifest, "lock": lock, "run_id": run_dir.name, "run_dir": str(run_dir),
        "infra": str(infra.path), "infra_commit": git(infra.path, "rev-parse", "HEAD", check=False) or "uncommitted",
        "plugin_version": VERSION, "plan_hash": plan_hash(infra, host),
        "base": [{"role": n, "vars": v} for n, v in base_items(manifest)],
        "verify_roles": [n for n, _ in base_items(manifest)
                         if any((d / n / "tasks" / "verify.yml").exists() for d in role_dirs(infra))],
        **(extra or {}),
    }}
    p = run_dir / "vars.json"
    write_json(p, data)
    return p


def playbook(rec: Recorder, infra: Infra, host: str, run_dir: Path, name: str, varsfile: Path, *,
             check: bool, tasks_file: str, log_file: str, vault: bool = True) -> int:
    cmd = [ansible_bin("ansible-playbook"), "-i", str(infra.path / "inventory.yml"), "-l", host,
           str(ROOT / "ansible/playbooks" / name), "-e", f"@{varsfile}", "-e", f"target={host}"]
    if vault:
        cmd += vault_args(infra, host)
    if check:
        cmd += ["--check", "--diff"]
    elif name == "site.yml":
        cmd += ["--diff"]
    return rec.run(cmd, env=ansible_env(infra, run_dir, tasks_file, log_file)).returncode


def read_tasks(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


# --------------------------------------------------------------------------- verbs

def cmd_validate(args) -> int:
    infra = Infra(find_infra(args.infra))
    m = load_manifest(infra, args.host)
    check_byo_compose(infra, m)
    inventory_host(infra, args.host)
    print(f"{infra.rel(infra.manifest_path(args.host))}: valid")
    return 0


def run_preflight(rec, infra, host, run_dir, manifest, lock) -> dict:
    varsfile = write_vars(infra, host, run_dir, manifest, lock)
    rc = playbook(rec, infra, host, run_dir, "preflight.yml", varsfile, check=False,
                  tasks_file="preflight-tasks.jsonl", log_file="preflight.log", vault=False)
    pf = run_dir / "preflight.json"
    data = json.loads(pf.read_text()) if pf.exists() else {}
    data["ok"] = rc == 0
    if rc != 0:
        fails = [t for t in read_tasks(run_dir / "preflight-tasks.jsonl") if t.get("failed")]
        data["failures"] = [f"{t['task']}: {t.get('msg', '')}" for t in fails]
    write_json(pf, data)
    return data


def cmd_plan(args, *, refresh: bool = False, title: str = "plan", rollback_of: str | None = None) -> int:
    infra = Infra(find_infra(args.infra))
    host = args.host
    manifest = load_manifest(infra, host)
    check_byo_compose(infra, manifest)
    inventory_host(infra, host)
    run_dir = infra.path / "runs" / run_id(host)
    rec = Recorder(run_dir)
    rec.note(f"hostwright {VERSION} {title} {host} by {git_identity(infra.path)}")

    old_lock = yaml_load(infra.lock_path(host)) if infra.lock_path(host).exists() else None
    print(f"== preflight {host}")
    pre = run_preflight(rec, infra, host, run_dir, manifest, old_lock or {})
    if not pre["ok"]:
        msg = "\n  - ".join(pre.get("failures") or ["see preflight.log"])
        write_plan(infra, host, run_dir, manifest, pre, [], [], status="preflight failed")
        raise HostwrightError(f"preflight failed for {host}:\n  - {msg}\nRecord: {infra.rel(run_dir)}")

    print(f"== resolving versions ({'refresh all' if refresh else 'new or changed references only'})")
    from . import lock as lockmod
    if args.no_resolve and old_lock:
        new_lock, notes = old_lock, []
    else:
        new_lock, notes = lockmod.resolve(manifest, old_lock, refresh=refresh, host=host, version=VERSION)
        if new_lock != old_lock:
            infra.lock_path(host).write_text("# Generated by hostwright. Do not edit; run `hostwright update`.\n" + yaml_dump(new_lock))
    for n in notes:
        print("  " + n)

    print(f"== dry run (ansible --check --diff) on {host}")
    varsfile = write_vars(infra, host, run_dir, manifest, new_lock, {"preflight": pre})
    rc = playbook(rec, infra, host, run_dir, "site.yml", varsfile, check=True,
                  tasks_file="check-tasks.jsonl", log_file="check.log")
    tasks = read_tasks(run_dir / "check-tasks.jsonl")
    status = "awaiting approval" if rc == 0 else "dry run failed"
    plan_path = write_plan(infra, host, run_dir, manifest, pre, tasks, notes, status=status, rollback_of=rollback_of)
    print(f"\nPlan: {infra.rel(plan_path)}  [{status}]")
    if rc != 0:
        return 1
    if not manifest.get("throwaway"):
        print("Next: review the plan, commit it with the manifest and lock, then run: hostwright apply " + host)
    else:
        print("Next: hostwright apply " + host)
    return 0


def summarize_diff(t: dict) -> str:
    d = t.get("diff") or ""
    return d if len(d) < 3000 else d[:3000] + "\n... (diff trimmed; full text in check.log)"


def planned_kernel(tasks: list[dict]) -> str:
    """The kernel a dry run would move the host to ('' if none): from tasks tagged hw_kernel_change."""
    for t in tasks:
        if "hw_kernel_change" in t.get("tags", []) and not t.get("skipped") and not t.get("failed") and t.get("msg"):
            return str(t["msg"]).strip()
    return ""


def write_plan(infra, host, run_dir, manifest, pre, tasks, notes, *, status, rollback_of=None) -> Path:
    changed = [t for t in tasks if t.get("changed") and not t.get("skipped")]
    failed = [t for t in tasks if t.get("failed") and not t.get("ignored")]
    risks: dict[str, list[str]] = {}
    for t in changed:
        for tag in t.get("tags", []):
            if tag.startswith("risk_"):
                risks.setdefault(tag, []).append(f"{t.get('role') or '-'}: {t['task']}")
    human = [t for t in changed if "human_step" in t.get("tags", [])]
    marker = pre.get("marker") or {}
    h = plan_hash(infra, host)
    drift = bool(marker) and marker.get("plan_hash") == h and changed
    head = git(infra.path, "rev-parse", "--short", "HEAD", check=False) or "uncommitted"

    lines = [f"# hostwright plan: {host}", "",
             f"- **Status:** {status}",
             f"- **Run:** `{run_dir.name}`",
             f"- **Planned by:** {git_identity(infra.path)} at {now_iso()}",
             f"- **Infra commit:** `{head}`; plugin hostwright {VERSION}",
             f"- **Plan hash:** `{h}`  (apply refuses if any input changes)",
             f"- **Throwaway host:** {'yes' if committed_throwaway(infra, host, manifest) else 'no: every apply needs approval'}"]
    if rollback_of:
        lines.append(f"- **Rollback** to the state applied by run `{rollback_of}`")
    if manifest.get("adr"):
        lines.append(f"- **Implements:** {', '.join(manifest['adr'])}")
    lines += ["", "## Server facts (preflight)", ""]
    for k in ("os", "kernel", "secure_boot", "disk_free_gb", "data_disk_free_gb", "memory_gb", "gpus", "internet",
              "nvidia_driver", "ssh_from"):
        if k in pre:
            lines.append(f"- {k.replace('_', ' ')}: {pre[k]}")
    if marker:
        lines.append(f"- last hostwright apply: run `{marker.get('run_id')}` at commit `{marker.get('infra_commit', '')[:10]}` on {marker.get('applied_at')}")
    else:
        lines.append("- last hostwright apply: none (first run on this host)")
    for w in pre.get("warnings", []):
        lines.append(f"- ⚠ {w}")

    kernel = planned_kernel(tasks)
    lines += ["", "## Kernel", ""]
    if kernel:
        lines.append(f"- ⚠ **{pre.get('kernel', 'running kernel')} -> {kernel}** (the host reboots into {kernel}; "
                     "apply refuses any other kernel)")
    else:
        lines.append(f"- no change (stays on {pre.get('kernel', 'the running kernel')}; apply refuses to boot any other)")

    lines += ["", "## Version changes (lock file)", ""]
    lines += [f"- {n}" for n in notes] or ["- none"]

    if marker.get("infra_commit"):
        md = git(infra.path, "diff", marker["infra_commit"], "--", infra.rel(infra.manifest_path(host)), check=False)
        lines += ["", "## Manifest changes since the last apply", ""]
        lines += (["```diff", md, "```"] if md else ["- none"])

    lines += ["", "## Risk flags", ""]
    if risks:
        for tag, items in risks.items():
            lines.append(f"- **{RISK_LABELS.get(tag, tag)}**")
            lines += [f"  - {i}" for i in items]
    else:
        lines.append("- none")
    if human or (pre.get("secure_boot") == "enabled" and any("nvidia" in (t.get("role") or "") for t in changed)):
        lines += ["", "## Human steps that may be needed", "",
                  "- Secure Boot is on and the NVIDIA driver changes. If the kernel module isn't signed by a key the "
                  "firmware trusts, the run pauses and asks someone at the console to enrol a MOK key during reboot. "
                  "Then run `hostwright resume " + host + "`."]
    if drift:
        lines += ["", "## ⚠ Drift", "",
                  "Nothing changed in git since the last apply, yet the dry run finds changes. Someone changed the "
                  "server outside hostwright. See the audit log on the host: `sudo ausearch --input-logs -k hostwright-exec -i`."]

    lines += ["", f"## Changes ({len(changed)})", ""]
    if not changed:
        lines.append("- none: the server already matches the manifest")
    for t in changed:
        tags = [x for x in t.get("tags", []) if x.startswith("risk_")]
        flag = " ⚠" if tags else ""
        lines.append(f"- **{t.get('role') or 'play'}** · {t['task']}{flag}")
        d = summarize_diff(t)
        if d.strip():
            lines += ["  ```diff", *["  " + x for x in d.splitlines()], "  ```"]
    if failed:
        lines += ["", "## Dry-run errors", ""]
        lines += [f"- {t.get('role') or 'play'} · {t['task']}: {t.get('msg', '')}" for t in failed]
    lines += ["", "## Approval", "",
              "`hostwright apply " + host + "` records who approved this plan, when and how in `approval.json` "
              "next to this file. This file is not changed after it is committed.", ""]
    path = run_dir / "plan.md"
    path.write_text("\n".join(lines))
    write_json(run_dir / "plan.json", {
        "host": host, "run_id": run_dir.name, "status": status, "plan_hash": h, "plugin_version": VERSION,
        "created_at": now_iso(), "planned_by": git_identity(infra.path), "infra_commit": head,
        "risks": risks, "changes": len(changed), "rollback_of": rollback_of, "kernel": kernel,
    })
    # Keep what this plan would apply, for a later rollback.
    shutil.copy(infra.manifest_path(host), run_dir / "manifest.yml")
    if infra.lock_path(host).exists():
        shutil.copy(infra.lock_path(host), run_dir / "lock.yml")
    return path


def latest_plan(infra: Infra, host: str, run: str | None) -> Path:
    runs = [infra.path / "runs" / run] if run else list(reversed(infra.runs(host)))
    for r in runs:
        pj = r / "plan.json"
        if pj.exists():
            return r
    raise HostwrightError(f"no plan for {host}. Run: hostwright plan {host}")


def cmd_apply(args, *, resume: bool = False) -> int:
    infra = Infra(find_infra(args.infra))
    host = args.host
    manifest = load_manifest(infra, host)
    run_dir = latest_plan(infra, host, args.run)
    plan = json.loads((run_dir / "plan.json").read_text())
    result_path = run_dir / "result.json"
    result = json.loads(result_path.read_text()) if result_path.exists() else {}

    if plan["status"] != "awaiting approval":
        raise HostwrightError(f"plan {run_dir.name} is '{plan['status']}', not applicable. Fix the problem and run: hostwright plan {host}")
    if result.get("status") in ("success", "verify failed", "failed"):
        raise HostwrightError(f"plan {run_dir.name} was already applied ({result['status']}). Run a new plan: hostwright plan {host}")
    if resume and result.get("status") != "paused":
        raise HostwrightError(f"plan {run_dir.name} is not paused; nothing to resume")
    if not resume and result.get("status") == "paused":
        raise HostwrightError(f"plan {run_dir.name} is paused at a human step. When it is done, run: hostwright resume {host}")
    current = plan_hash(infra, host)
    if current != plan["plan_hash"]:
        raise HostwrightError(f"plan {run_dir.name} is stale: the manifest, lock, inventory, vault or roles changed "
                              f"since it was made. Run: hostwright plan {host}")
    throwaway = committed_throwaway(infra, host, manifest)
    if manifest.get("throwaway") and not throwaway:
        print("Note: throwaway: true is not committed yet, so this host is treated as a real server.")
    if not throwaway:
        dirty = git_dirty(infra.path, [infra.manifest_path(host), infra.lock_path(host), run_dir / "plan.md",
                                       run_dir / "plan.json", infra.path / "inventory.yml"])
        if dirty:
            raise HostwrightError("commit the plan before applying it (audit trail). Uncommitted:\n  - " + "\n  - ".join(dirty) +
                                  f"\nFor example: git -C {infra.path} add -A servers/{host}.yml servers/{host}.lock.yml "
                                  f"{infra.rel(run_dir)} && git -C {infra.path} commit -m 'hostwright plan {host}'")

    rec = Recorder(run_dir)
    approver = git_identity(infra.path)
    if resume:
        how = "resume of an approved plan"
    elif throwaway:
        how = "throwaway host: no approval needed"
    elif sys.stdin.isatty() and not args.approve:
        print(f"Apply plan {run_dir.name} to {host}? Risks: {', '.join(plan['risks']) or 'none'}")
        typed = input(f"Type the host name ({host}) to approve: ").strip()
        if typed != host:
            raise HostwrightError("not approved")
        how = "typed confirmation in a terminal"
    elif args.approve:
        how = ("Claude Code permission prompt (hostwright approval hook)" if os.environ.get("CLAUDECODE")
               else "--approve flag")
    else:
        raise HostwrightError("no terminal to confirm in. Re-run with --approve after reviewing the plan.")
    approval = {"approved_by": approver, "approved_at": now_iso(), "method": how, "plan_hash": current}
    if not resume:  # plan.md stays exactly as committed; the approval is its own file
        write_json(run_dir / "approval.json", approval)
    rec.note(f"{'resume' if resume else 'apply'} {host} approved by {approver} ({how})")

    lock = yaml_load(infra.lock_path(host)) if infra.lock_path(host).exists() else {}
    varsfile = write_vars(infra, host, run_dir, manifest, lock,
                          {"approved_by": approver, "planned_kernel": plan.get("kernel") or ""})
    n = len(list(run_dir.glob("apply*-tasks.jsonl")))
    suffix = f"-{n + 1}" if n else ""
    print(f"== apply {host}")
    rc = playbook(rec, infra, host, run_dir, "site.yml", varsfile, check=False,
                  tasks_file=f"apply{suffix}-tasks.jsonl", log_file=f"apply{suffix}.log")
    tasks = read_tasks(run_dir / f"apply{suffix}-tasks.jsonl")
    steps = [t for t in tasks if t.get("failed") and HUMAN_STEP in str(t.get("msg", ""))]
    if steps:
        text = str(steps[-1]["msg"]).split(HUMAN_STEP, 1)[1].lstrip(": ")
        write_json(result_path, {"status": "paused", "at": now_iso(), "instructions": text})
        (run_dir / "human-step.md").write_text(f"# Human step needed on {host}\n\n{text}\n\nThen run: `hostwright resume {host}`\n")
        print(f"\n⏸  PAUSED: a human step is needed on {host}.\n\n{text}\n\nWhen it is done, run: hostwright resume {host}")
        return 3
    if rc != 0:
        failed = [t for t in tasks if t.get("failed") and not t.get("ignored")]
        where = f"{failed[-1].get('role') or 'play'} · {failed[-1]['task']}: {failed[-1].get('msg', '')}" if failed else "see apply.log"
        write_json(result_path, {"status": "failed", "at": now_iso(), "failed_at": where})
        if any(t.get("status") == "unreachable" for t in tasks):
            print("\nThe host became unreachable. If the firewall changed, its safety net restores the previous "
                  "rules within 3 minutes; wait, then run: hostwright plan " + host)
        print(f"\n✗ apply failed at: {where}\nNever fix the server by hand: fix the manifest or role in git, then plan again."
              f"\nTo go back to the last good state: hostwright rollback {host}")
        return 1
    shutil.copy(run_dir / "manifest.yml", run_dir / "manifest.applied.yml")
    if (run_dir / "lock.yml").exists():
        shutil.copy(run_dir / "lock.yml", run_dir / "lock.applied.yml")
    print(f"== verify {host}")
    ok = run_verify(rec, infra, host, run_dir, manifest, lock)
    status = "success" if ok else "verify failed"
    write_json(result_path, {"status": status, "at": now_iso(), "approved_by": approver})
    print(f"\n{'✓' if ok else '✗'} {status}. Record: {infra.rel(run_dir)}")
    if not ok:
        print(f"The deploy failed verification. Propose a rollback with: hostwright rollback {host}")
    print("Commit the run record: git add " + infra.rel(run_dir) + f" && git commit -m 'hostwright apply {host}: {status}'")
    return 0 if ok else 1


def run_verify(rec, infra, host, run_dir, manifest, lock) -> bool:
    varsfile = write_vars(infra, host, run_dir, manifest, lock)
    rc = playbook(rec, infra, host, run_dir, "verify.yml", varsfile, check=False,
                  tasks_file="verify-tasks.jsonl", log_file="verify.log")
    tasks = read_tasks(run_dir / "verify-tasks.jsonl")
    lines = [f"verify {host} at {now_iso()}", ""]
    hard_fail = False
    for t in tasks:
        tags = t.get("tags", [])
        failed = t.get("failed")
        if failed and "verify_warn" not in tags:
            hard_fail = True
        if ("verify" not in tags and not failed) or t.get("skipped"):
            continue
        if t.get("skipped"):
            mark = "SKIP"
        elif failed:
            mark = "WARN" if "verify_warn" in tags else "FAIL"
        else:
            mark = "PASS"
        label = t["task"] + (f" [{t['item']}]" if t.get("item") else "")
        detail = t.get("msg") or (t.get("stderr") or t.get("stdout") or "")
        lines.append(f"{mark}  {t.get('role') or '-'}: {label}" + (f"  ({str(detail)[:300]})" if mark in ("FAIL", "WARN") and detail else ""))
    ok = rc == 0 and not hard_fail
    lines += ["", "RESULT: " + ("PASS" if ok else "FAIL")]
    (run_dir / "verify.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return ok


def cmd_verify(args) -> int:
    infra = Infra(find_infra(args.infra))
    manifest = load_manifest(infra, args.host)
    run_dir = infra.path / "runs" / (run_id(args.host))
    run_dir = run_dir.with_name(run_dir.name.replace(f"-{args.host}", f"-verify-{args.host}"))
    rec = Recorder(run_dir)
    lock = yaml_load(infra.lock_path(args.host)) if infra.lock_path(args.host).exists() else {}
    ok = run_verify(rec, infra, args.host, run_dir, manifest, lock)
    write_json(run_dir / "result.json", {"status": "verify passed" if ok else "verify failed", "at": now_iso()})
    return 0 if ok else 1


def cmd_rollback(args) -> int:
    infra = Infra(find_infra(args.infra))
    host = args.host
    current_lock = infra.lock_path(host).read_text() if infra.lock_path(host).exists() else ""
    current_manifest = infra.manifest_path(host).read_text()
    good = []
    for r in infra.runs(host):
        res = r / "result.json"
        if res.exists() and json.loads(res.read_text()).get("status") == "success" and (r / "manifest.applied.yml").exists():
            good.append(r)
    target = None
    for r in reversed(good):
        lk = (r / "lock.applied.yml").read_text() if (r / "lock.applied.yml").exists() else ""
        if lk != current_lock or (r / "manifest.applied.yml").read_text() != current_manifest:
            target = r
            break
    if not target:
        raise HostwrightError(f"no earlier successful apply of {host} that differs from the current manifest and lock")
    import re
    restored = (target / "manifest.applied.yml").read_text()
    cur = re.search(r"(?m)^throwaway:.*$", current_manifest)
    cur_line = cur.group(0) if cur else "throwaway: false"
    if re.search(r"(?m)^throwaway:.*$", restored):
        restored = re.sub(r"(?m)^throwaway:.*$", cur_line, restored)
    else:
        restored = restored.rstrip("\n") + "\n" + cur_line + "\n"
    infra.manifest_path(host).write_text(restored)  # rollback never changes whether the host is throwaway
    if (target / "lock.applied.yml").exists():
        shutil.copy(target / "lock.applied.yml", infra.lock_path(host))
    print(f"Restored servers/{host}.yml and the lock from run {target.name}. Planning the rollback:")
    args.no_resolve = True
    return cmd_plan(args, title="rollback plan", rollback_of=target.name)


def cmd_adopt(args) -> int:
    infra = Infra(find_infra(args.infra))
    host = args.host
    inventory_host(infra, host)
    run_dir = infra.path / "runs" / run_id(host).replace(f"-{host}", f"-adopt-{host}")
    rec = Recorder(run_dir)
    varsfile = run_dir / "vars.json"
    write_json(varsfile, {"hostwright": {"host": host, "run_dir": str(run_dir), "facts_file": str(infra.path / "servers" / f"{host}.facts.yml")}})
    rc = playbook(rec, infra, host, run_dir, "adopt.yml", varsfile, check=False,
                  tasks_file="adopt-tasks.jsonl", log_file="adopt.log", vault=False)
    if rc == 0:
        print(f"Snapshot written: servers/{host}.facts.yml (read-only, nothing was changed on {host}).")
        if not infra.manifest_path(host).exists():
            print(f"Next: write servers/{host}.yml from what you want hostwright to own, then: hostwright plan {host}")
    return rc


def cmd_status(args) -> int:
    infra = Infra(find_infra(args.infra))
    for r in infra.runs(args.host)[-args.n:]:
        plan = json.loads((r / "plan.json").read_text()) if (r / "plan.json").exists() else {}
        res = json.loads((r / "result.json").read_text()) if (r / "result.json").exists() else {}
        print(f"{r.name:45} plan: {plan.get('status', '-'):20} result: {res.get('status', '-')}")
    return 0


def cmd_init(args) -> int:
    dest = Path(args.dir).resolve()
    if dest.exists() and any(dest.iterdir()):
        raise HostwrightError(f"{dest} is not empty")
    shutil.copytree(ROOT / "templates/infra", dest, dirs_exist_ok=True)
    print(f"Created {dest}. Edit inventory.yml and servers/example.yml, then: hostwright plan <host>")
    return 0


# --------------------------------------------------------------------------- main

def main(argv: list[str]) -> int:
    p = argparse.ArgumentParser(prog="hostwright", description="Plan, approve, apply and record server deployments.")
    p.add_argument("--infra", help="infra folder (default: $HOSTWRIGHT_INFRA, ./infra, or nearest parent with inventory.yml)")
    p.add_argument("--version", action="version", version=f"hostwright {VERSION}")
    sub = p.add_subparsers(dest="verb", required=True)
    sub.add_parser("setup", help="install the pinned Ansible tooling for this hostwright version")
    sp = sub.add_parser("init", help="create a new infra folder")
    sp.add_argument("dir")
    for verb, helptext in [("validate", "check a manifest without touching the server"),
                           ("adopt", "read-only snapshot of an existing server into servers/<host>.facts.yml"),
                           ("plan", "preflight, resolve versions, dry run, write the plan"),
                           ("update", "like plan, but re-resolve every version (image digests, model commits)"),
                           ("apply", "apply the latest approved plan, then verify"),
                           ("resume", "continue a plan paused at a human step"),
                           ("verify", "run the fast deployment checks"),
                           ("rollback", "restore the last good manifest and lock, and plan going back to it"),
                           ("status", "list recent runs")]:
        sp = sub.add_parser(verb, help=helptext)
        sp.add_argument("host")
        if verb in ("plan", "update"):
            sp.add_argument("--no-resolve", action="store_true", help="use the lock as it is")
        if verb in ("apply", "resume"):
            sp.add_argument("--run", help="a specific run id (default: the latest plan)")
            sp.add_argument("--approve", action="store_true", help="approve without a terminal prompt (used by the skill; gated by the hook)")
        if verb == "rollback":
            sp.add_argument("--run", help=argparse.SUPPRESS)
        if verb == "status":
            sp.add_argument("-n", type=int, default=15)
    args = p.parse_args(argv)
    if not hasattr(args, "no_resolve"):
        args.no_resolve = False
    try:
        return {
            "setup": cmd_setup, "init": cmd_init, "validate": cmd_validate, "adopt": cmd_adopt,
            "plan": cmd_plan, "update": lambda a: cmd_plan(a, refresh=True, title="update plan"),
            "apply": cmd_apply, "resume": lambda a: cmd_apply(a, resume=True), "verify": cmd_verify,
            "rollback": cmd_rollback, "status": cmd_status,
        }[args.verb](args)
    except HostwrightError as e:
        print(f"hostwright: {e}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        return 130
