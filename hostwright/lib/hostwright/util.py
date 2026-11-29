"""Shared helpers: paths, the infra repo, hashing, and the command recorder."""
from __future__ import annotations

import datetime as _dt
import hashlib
import json
import os
import shlex
import subprocess
import sys
from pathlib import Path

ROOT = Path(os.environ.get("HOSTWRIGHT_ROOT", Path(__file__).resolve().parents[2]))
VERSION = (ROOT / "VERSION").read_text().strip()
MAX_OUTPUT_LINES = 400  # per command, in commands.log; head and tail are kept


class HostwrightError(Exception):
    """An error the user can act on. Printed without a traceback."""


def now_iso() -> str:
    return _dt.datetime.now(_dt.timezone.utc).astimezone().isoformat(timespec="seconds")


def run_id(host: str) -> str:
    return _dt.datetime.now().strftime("%Y%m%d-%H%M%S") + "-" + host


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes()) if path.exists() else "absent"


def sha256_tree(path: Path) -> str:
    """Hash of every file under path (names and contents), ignoring caches."""
    h = hashlib.sha256()
    if not path.exists():
        return "absent"
    for p in sorted(path.rglob("*")):
        if p.is_file() and "__pycache__" not in p.parts and not p.name.endswith(".pyc"):
            h.update(str(p.relative_to(path)).encode())
            h.update(b"\0")
            h.update(p.read_bytes())
            h.update(b"\0")
    return h.hexdigest()


def find_infra(explicit: str | None) -> Path:
    """The infra repo: --infra, $HOSTWRIGHT_INFRA, ./infra, or the nearest parent holding inventory.yml + servers/."""
    candidates = []
    if explicit:
        candidates.append(Path(explicit))
    if os.environ.get("HOSTWRIGHT_INFRA"):
        candidates.append(Path(os.environ["HOSTWRIGHT_INFRA"]))
    cwd = Path.cwd()
    candidates.append(cwd / "infra")
    candidates.extend([cwd, *cwd.parents])
    for c in candidates:
        if (c / "inventory.yml").is_file() and (c / "servers").is_dir():
            return c.resolve()
    raise HostwrightError(
        "No infra folder found (needs inventory.yml and servers/). "
        "Pass --infra PATH, set HOSTWRIGHT_INFRA, or create one with: hostwright init <dir>"
    )


def git(infra: Path, *args: str, check: bool = True) -> str:
    r = subprocess.run(["git", "-C", str(infra), *args], capture_output=True, text=True)
    if check and r.returncode != 0:
        raise HostwrightError(f"git {' '.join(args)} failed: {r.stderr.strip()}")
    return r.stdout.strip()


def git_identity(infra: Path) -> str:
    name = git(infra, "config", "user.name", check=False) or os.environ.get("USER", "unknown")
    email = git(infra, "config", "user.email", check=False)
    return f"{name} <{email}>" if email else name


def git_dirty(infra: Path, paths: list[Path]) -> list[str]:
    """Paths (relative to the repo) that are untracked or modified."""
    rels = [str(p) for p in paths if p.exists()]
    if not rels:
        return []
    r = subprocess.run(["git", "-C", str(infra), "status", "--porcelain", "--untracked-files=all", "--", *rels],
                       capture_output=True, text=True)
    return [line[3:] for line in r.stdout.splitlines() if line.strip()]


def _trim(text: str) -> str:
    lines = text.splitlines()
    if len(lines) <= MAX_OUTPUT_LINES:
        return text
    keep = MAX_OUTPUT_LINES // 2
    return "\n".join(lines[:keep] + [f"... [{len(lines) - 2 * keep} lines trimmed by hostwright] ..."] + lines[-keep:])


class Recorder:
    """Runs commands and appends each one, with full output, to <run>/commands.log."""

    def __init__(self, run_dir: Path | None):
        self.run_dir = run_dir
        if run_dir:
            run_dir.mkdir(parents=True, exist_ok=True)

    def note(self, text: str) -> None:
        if self.run_dir:
            with open(self.run_dir / "commands.log", "a") as f:
                f.write(f"# {now_iso()} {text}\n")

    def run(self, cmd: list[str], *, env: dict | None = None, cwd: Path | None = None,
            stream: bool = True, check: bool = False) -> subprocess.CompletedProcess:
        start = now_iso()
        proc = subprocess.Popen(cmd, cwd=cwd, env={**os.environ, **(env or {})},
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
        chunks = []
        assert proc.stdout
        for line in proc.stdout:
            chunks.append(line)
            if stream:
                sys.stdout.write(line)
                sys.stdout.flush()
        rc = proc.wait()
        out = "".join(chunks)
        if self.run_dir:
            with open(self.run_dir / "commands.log", "a") as f:
                f.write(f"$ {shlex.join(cmd)}\n")
                f.write(f"# started {start}  ended {now_iso()}  exit {rc}\n")
                f.write(_trim(out).rstrip("\n") + "\n\n")
        cp = subprocess.CompletedProcess(cmd, rc, out, "")
        if check and rc != 0:
            raise HostwrightError(f"command failed (exit {rc}): {shlex.join(cmd)}")
        return cp


def write_json(path: Path, data) -> None:
    path.write_text(json.dumps(data, indent=2, sort_keys=False) + "\n")
