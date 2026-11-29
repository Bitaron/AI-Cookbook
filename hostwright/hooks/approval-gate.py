#!/usr/bin/env python3
"""PreToolUse hook for Bash. Enforces hostwright's rules outside the model's control:

- `hostwright apply|resume <host>` on a host whose manifest is not `throwaway: true` -> ask (you approve in Claude Code).
- raw `ansible-playbook`, ad-hoc `ansible -m/-a`, `ansible-vault view|edit|decrypt` -> deny (use hostwright).
- `ssh`/`scp`/`rsync` naming a host from inventory.yml -> ask (servers are never fixed by hand).
Standard library only. Prints nothing (normal permission flow) when no rule matches.
"""
import json
import os
import re
import sys
from pathlib import Path


def out(decision, reason):
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                             "permissionDecision": decision,
                                             "permissionDecisionReason": reason}}))
    sys.exit(0)


def find_infra(cmd, cwd):
    m = re.search(r"--infra[= ](\S+)", cmd)
    cands = []
    if m:
        p = Path(os.path.expanduser(m.group(1)))
        cands.append(p if p.is_absolute() else cwd / p)
    if os.environ.get("HOSTWRIGHT_INFRA"):
        cands.append(Path(os.environ["HOSTWRIGHT_INFRA"]))
    cands += [cwd / "infra", cwd, *cwd.parents]
    for c in cands:
        if (c / "inventory.yml").is_file() and (c / "servers").is_dir():
            return c
    return None


def is_throwaway(infra, host):
    """Throwaway only if the working copy AND the committed manifest (git HEAD) both say so."""
    import subprocess
    pat = r"(?m)^throwaway:\s*(true|yes)\s*(#.*)?$"
    f = infra / "servers" / f"{host}.yml"
    if not f.is_file() or not re.search(pat, f.read_text()):
        return False
    top = subprocess.run(["git", "-C", str(infra), "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    if top.returncode != 0:
        return False
    rel = f.resolve().relative_to(Path(top.stdout.strip()).resolve())
    head = subprocess.run(["git", "-C", str(infra), "show", f"HEAD:{rel}"], capture_output=True, text=True)
    return head.returncode == 0 and re.search(pat, head.stdout) is not None


def inventory_names(infra):
    text = (infra / "inventory.yml").read_text()
    names = set(re.findall(r"(?m)^\s+([A-Za-z0-9][A-Za-z0-9._-]*):\s*(?:#.*)?$", text))
    names |= set(re.findall(r"ansible_host:\s*['\"]?([^\s'\"#]+)", text))
    skip = {"all", "hosts", "children", "vars"}
    return {n for n in names if n not in skip and not n.startswith("ansible_") and not n.startswith("hostwright_")}


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        return
    if data.get("tool_name") != "Bash":
        return
    cmd = (data.get("tool_input") or {}).get("command", "")
    cwd = Path(data.get("cwd") or os.getcwd())
    sep = r"(?:^|[\s;&|()/`])"

    if re.search(sep + r"ansible-playbook\b", cmd) or re.search(sep + r"ansible\s+\S+.*\s-(m|a)\s", cmd) \
            or re.search(sep + r"ansible-vault\s+(view|edit|decrypt)\b", cmd):
        out("deny", "hostwright rule: don't run Ansible directly. Use `hostwright plan <host>` and "
                    "`hostwright apply <host>` so every change is planned, approved and recorded.")

    m = re.search(sep + r"hostwright\s+(?:--infra[= ]\S+\s+)?(apply|resume)\s+([A-Za-z0-9-]+)", cmd)
    if m:
        verb, host = m.groups()
        infra = find_infra(cmd, cwd)
        if infra and is_throwaway(infra, host):
            return
        where = f" Review {infra}/runs/<latest>-{host}/plan.md first." if infra else ""
        out("ask", f"hostwright {verb} changes the real server '{host}' (not a throwaway host).{where} "
                   "Allow only if you have read the plan and its risk flags.")

    if re.search(sep + r"(ssh|scp|rsync|sftp)\s", cmd):
        infra = find_infra(cmd, cwd)
        if infra:
            hit = [n for n in inventory_names(infra) if re.search(r"(?<![\w.-])" + re.escape(n) + r"(?![\w.-])", cmd)]
            if hit:
                out("ask", f"Direct SSH to a hostwright-managed host ({', '.join(sorted(hit))}). Servers are never "
                           "fixed by hand: allow only for read-only inspection.")


if __name__ == "__main__":
    main()
