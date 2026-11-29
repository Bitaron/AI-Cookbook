"""Write one JSON line per task result to $HOSTWRIGHT_TASKS_FILE (the run record).

Each line has the task name, role, module, its tags (risk flags come from tags), whether it changed,
failed or was skipped, the diff, and for command/shell tasks the exact command with its output.
Results of no_log tasks arrive here already censored by Ansible, and their arguments are not written.
Long outputs are trimmed to their first and last lines.
"""
from __future__ import annotations

import json
import os
import time

from ansible.plugins.callback import CallbackBase

DOCUMENTATION = """
name: hostwright_record
type: notification
short_description: hostwright run record (JSON lines per task)
description: Writes every task result to the file named by HOSTWRIGHT_TASKS_FILE.
requirements: [enable in callbacks_enabled]
"""

MAX_LINES = 200


def _trim(value):
    if not isinstance(value, str):
        return value
    lines = value.splitlines()
    if len(lines) <= MAX_LINES:
        return value
    keep = MAX_LINES // 2
    return "\n".join(lines[:keep] + [f"... [{len(lines) - 2 * keep} lines trimmed] ..."] + lines[-keep:])


def _diff_text(result):
    diffs = result.get("diff")
    if not diffs:
        return ""
    if isinstance(diffs, dict):
        diffs = [diffs]
    out = []
    for d in diffs:
        if not isinstance(d, dict):
            continue
        if d.get("prepared"):
            out.append(str(d["prepared"]))
            continue
        before, after = d.get("before", ""), d.get("after", "")
        hb, ha = d.get("before_header", "before"), d.get("after_header", "after")
        if isinstance(before, (dict, list)) or isinstance(after, (dict, list)):
            before, after = json.dumps(before, indent=1, default=str), json.dumps(after, indent=1, default=str)
        if before != after:
            import difflib
            out.extend(difflib.unified_diff(str(before).splitlines(), str(after).splitlines(),
                                            fromfile=str(hb), tofile=str(ha), lineterm=""))
    return _trim("\n".join(out))


class CallbackModule(CallbackBase):
    CALLBACK_VERSION = 2.0
    CALLBACK_TYPE = "notification"
    CALLBACK_NAME = "hostwright_record"
    CALLBACK_NEEDS_ENABLED = True

    def __init__(self):
        super().__init__()
        self.path = os.environ.get("HOSTWRIGHT_TASKS_FILE")

    def _write(self, result, status, ignored=False):
        if not self.path:
            return
        task = result._task
        r = result._result or {}
        no_log = bool(task.no_log)
        role = task._role.get_name(include_role_fqcn=False) if task._role else None
        entry = {
            "time": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
            "host": result._host.get_name(),
            "role": role,
            "task": task.get_name().split(" : ", 1)[1] if role and task.get_name().startswith(role + " : ") else task.get_name(),
            "action": task.action,
            "tags": sorted(set(task.tags or [])),
            "status": status,
            "changed": bool(r.get("changed", False)),
            "failed": status in ("failed", "unreachable"),
            "skipped": status == "skipped",
            "ignored": ignored,
        }
        if "_ansible_item_label" in r or "item" in r:
            entry["item"] = str(r.get("_ansible_item_label", r.get("item")))[:300]
        if no_log:
            entry["censored"] = True
            if r.get("msg") and status == "failed":
                entry["msg"] = "censored (no_log)"
        else:
            entry["args"] = {k: (v if len(str(v)) < 500 else str(v)[:500] + "...") for k, v in (task.args or {}).items()
                             if not k.startswith("_")}
            for k in ("msg", "cmd", "rc", "stdout", "stderr"):
                if k in r:
                    entry[k] = _trim(r[k]) if isinstance(r[k], str) else r[k]
            entry["diff"] = _diff_text(r)
        if r.get("results") and not no_log:  # loops: keep a compact per-item view
            entry["items"] = [{"item": str(x.get("_ansible_item_label", x.get("item")))[:200],
                               "changed": bool(x.get("changed")), "failed": bool(x.get("failed")),
                               "msg": _trim(x.get("msg", "")) if isinstance(x.get("msg", ""), str) else ""}
                              for x in r["results"] if isinstance(x, dict)]
            if not entry.get("diff"):
                entry["diff"] = "\n".join(_diff_text(x) for x in r["results"] if isinstance(x, dict)).strip()
            if not entry.get("msg"):
                msgs = [x.get("msg") for x in r["results"] if isinstance(x, dict) and x.get("failed") and x.get("msg")]
                if msgs:
                    entry["msg"] = str(msgs[-1])
        with open(self.path, "a") as f:
            f.write(json.dumps(entry, default=str) + "\n")

    def v2_runner_on_ok(self, result):
        self._write(result, "ok")

    def v2_runner_on_failed(self, result, ignore_errors=False):
        self._write(result, "failed", ignored=ignore_errors)

    def v2_runner_on_skipped(self, result):
        self._write(result, "skipped")

    def v2_runner_on_unreachable(self, result):
        self._write(result, "unreachable")
