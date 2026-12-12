#!/usr/bin/env python3
"""Render Arazzo-lite usage flows as Mermaid diagrams.

The flow YAML is the only source of truth. This script writes generated
Mermaid next to it and can check that what is committed is current.

Inputs (files or folders; folders are searched recursively):
  *.md         every top-level ```yaml block whose first key is `flow:`
  *.flow.yaml  one flow per YAML document (separate several with ---)

Outputs:
  *.md         a generated ```mermaid sequenceDiagram block right after each
               flow block, between featuremap:diagram markers
  *.flow.yaml  a sibling *.flow.md that holds the diagrams
  index        one page (default <first folder>/flows.md) with the flow
               graph and the evidence coverage view for the whole map

Usage:
  render_flows.py [PATH ...] [--index FILE | --no-index] [--check]

  --check   change nothing; list every generated block or file that is
            missing or differs from a fresh render, and exit 1 if any.

Exit codes: 0 ok, 1 stale (with --check), 2 invalid flow or bad usage.
Notation: docs/research/usage-flow-notation.md (section 4).
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

try:
    import yaml
except ImportError:  # pragma: no cover
    sys.exit("render_flows.py needs PyYAML: `pip install pyyaml`, "
             "or run it with `uv run --with pyyaml python render_flows.py`.")

RENDERER = "featuremap render_flows 1"
GENERATED = "<!-- featuremap:generated"
DIAGRAM_BEGIN = "<!-- featuremap:diagram"
DIAGRAM_END = "<!-- /featuremap:diagram -->"

EVIDENCE = ["Verified", "Traced", "Inferred", "Unknown"]  # strongest first
# Translucent bands, so they read on light and dark themes alike.
BAND = {
    "Verified": "rgba(46, 160, 67, 0.18)",
    "Traced": "rgba(56, 132, 255, 0.18)",
    "Inferred": "rgba(212, 150, 30, 0.22)",
    "Unknown": "rgba(128, 128, 128, 0.18)",
}
NODE_STYLE = {
    "Verified": "fill:#d3f0d8,stroke:#2ea043,color:#1f2328",
    "Traced": "fill:#d6e4fd,stroke:#3884ff,color:#1f2328",
    "Inferred": "fill:#fbe8c4,stroke:#d4961e,color:#1f2328",
    "Unknown": "fill:#e4e4e4,stroke:#808080,color:#1f2328,stroke-dasharray:4 3",
}
ENTITY = {"#": "#35;", ";": "#59;", "<": "#lt;", ">": "#gt;", '"': "#quot;"}
TARGETS = ("call", "op", "flow", "send", "receive")
STEP_REF = re.compile(r"\$(steps|workflows)\.([A-Za-z0-9_.-]+?)\.outputs\.([A-Za-z0-9_.-]+)")
INPUT_REF = re.compile(r"\$inputs\.([A-Za-z0-9_-]+)")
STATUS_EQ = re.compile(r"^\s*\$statusCode\s*==\s*(\d{3})\s*$")
FENCE = re.compile(r"^(`{3,}|~{3,})\s*([^\s`]*)")


class FlowError(Exception):
    """A flow that cannot be rendered."""


@dataclass
class Flow:
    data: dict
    source: Path
    line: int  # 1-based line of the flow's first YAML line, for messages
    warnings: list[str] = field(default_factory=list)

    @property
    def id(self) -> str:
        return str(self.data["flow"])

    @property
    def where(self) -> str:
        return f"{self.source}:{self.line}"

    def steps(self) -> list[dict]:
        return self.data.get("steps") or []

    def evidence(self, step: dict) -> str:
        value = step.get("evidence")
        return value if value in EVIDENCE else "Unknown"

    def weakest(self) -> str:
        levels = [self.evidence(s) for s in self.steps()] or ["Unknown"]
        return max(levels, key=EVIDENCE.index)


# ---------------------------------------------------------------- validation

def as_list(value) -> list:
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


def strings_in(value):
    """Yield every string inside a nested YAML value."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for v in value.values():
            yield from strings_in(v)
    elif isinstance(value, list):
        for v in value:
            yield from strings_in(v)


def validate(flow: Flow) -> None:
    """Raise FlowError for what blocks rendering; record warnings for the rest."""
    d = flow.data
    if not isinstance(d.get("flow"), str) or not d["flow"].strip():
        raise FlowError(f"{flow.where}: `flow:` must be a non-empty string")
    steps = d.get("steps")
    if not isinstance(steps, list) or not steps:
        raise FlowError(f"{flow.where}: flow {flow.id} needs a non-empty `steps:` list")

    seen: list[str] = []
    for n, step in enumerate(steps, 1):
        if not isinstance(step, dict) or not step.get("id"):
            raise FlowError(f"{flow.where}: flow {flow.id} step {n} needs an `id:`")
        sid = str(step["id"])
        if sid in seen:
            raise FlowError(f"{flow.where}: flow {flow.id} has two steps with id {sid}")
        targets = [t for t in TARGETS if t in step]
        if len(targets) != 1:
            raise FlowError(f"{flow.where}: flow {flow.id} step {sid} needs exactly one of "
                            f"{', '.join(TARGETS)} (found {', '.join(targets) or 'none'})")
        if "evidence" not in step:
            flow.warnings.append(f"step {sid}: no `evidence:`; shown as Unknown")
        elif step["evidence"] not in EVIDENCE:
            flow.warnings.append(f"step {sid}: evidence {step['evidence']!r} is not one of "
                                 f"{', '.join(EVIDENCE)}; shown as Unknown")
        for text in strings_in({k: v for k, v in step.items() if k != "outputs"}):
            for kind, ref, _ in STEP_REF.findall(text):
                if kind == "steps" and ref not in seen:
                    flow.warnings.append(f"step {sid}: refers to $steps.{ref}, which is not an "
                                         f"earlier step")
        for action in as_list(step.get("on_success")) + as_list(step.get("on_failure")):
            if isinstance(action, dict) and "goto" in action:
                target = str(action["goto"])
                if target not in [str(s.get("id")) for s in steps if isinstance(s, dict)]:
                    flow.warnings.append(f"step {sid}: goto {target} is not a step of this flow")
        seen.append(sid)

    declared = set((d.get("inputs") or {}).keys()) if isinstance(d.get("inputs"), dict) else set()
    for text in strings_in(steps):
        for name in INPUT_REF.findall(text):
            if name not in declared:
                flow.warnings.append(f"$inputs.{name} is used but not declared under `inputs:`")
    flow.warnings[:] = list(dict.fromkeys(flow.warnings))


# ------------------------------------------------------------------- mermaid

def esc(text) -> str:
    """Make text safe inside a Mermaid label (entity codes, one line)."""
    text = " ".join(str(text).split())
    return re.sub(r'[#;<>"]', lambda m: ENTITY[m.group()], text)


def short_ref(text: str) -> str | None:
    """`Bearer {$steps.login.outputs.token}` -> `login.token`."""
    m = STEP_REF.search(text)
    return f"{m.group(2)}.{m.group(3)}" if m else None


def handoffs(step: dict) -> list[str]:
    """Values the step takes from earlier steps or flows: `field ← step.output`."""
    out = []
    with_ = step.get("with") or {}
    if isinstance(with_, dict):
        for key, value in with_.items():
            ref = short_ref(value) if isinstance(value, str) else None
            if ref:
                name = str(key).split(".", 1)[1] if "." in str(key) else str(key)
                out.append(f"{name} ← {ref}")
    return out


def criterion_text(c) -> str:
    return str(c.get("condition", "")) if isinstance(c, dict) else str(c)


def expected_status(step: dict) -> str:
    for c in as_list(step.get("expect")):
        text = criterion_text(c)
        m = STATUS_EQ.match(text)
        if m:
            return m.group(1)
        if "$statusCode" in text:
            return text.replace("$statusCode", "status").strip()
    return "ok"


def when_text(when) -> str:
    texts = [criterion_text(c) for c in as_list(when)]
    if len(texts) == 1 and STATUS_EQ.match(texts[0]):
        return STATUS_EQ.match(texts[0]).group(1)
    return " and ".join(texts) or "otherwise"


def action_text(action: dict) -> str:
    if "retry" in action:
        r = action["retry"] if isinstance(action["retry"], dict) else {}
        limit, after = r.get("limit", 1), r.get("after")
        text = f"retry ≤{limit}" + (f" after {after}s" if after is not None else "")
        return text + (f" then → {action['goto']}" if "goto" in action else "")
    if "goto" in action:
        return f"→ {action['goto']}"
    if "end" in action:
        reason = action["end"]
        return "end" if reason in (True, None, "") else f"end · {reason}"
    return "continue"


class Lanes:
    def __init__(self, flow: Flow):
        consumers = [str(c) for c in as_list(flow.data.get("consumers"))]
        self.actor = ", ".join(consumers) or "client"
        self.default = str(flow.data.get("service") or "app")
        self.ids: dict[str, str] = {}

    def of(self, step: dict) -> str:
        name = str(step.get("service") or self.default)
        if name not in self.ids:
            self.ids[name] = f"S{len(self.ids) + 1}"
        return self.ids[name]

    def header(self) -> list[str]:
        lines = [f"    actor C as {esc(self.actor)}"]
        lines += [f"    participant {pid} as {esc(name)}" for name, pid in self.ids.items()]
        return lines


def render_step(flow: Flow, step: dict, lane: str) -> list[str]:
    sid = str(step["id"])
    ev = flow.evidence(step)
    hand = handoffs(step)
    hand_txt = f" ({', '.join(hand)})" if hand else ""
    outputs = list((step.get("outputs") or {}).keys())
    gives = f" · {', '.join(map(str, outputs))}" if outputs else ""
    body: list[str] = []

    if "flow" in step:
        body.append(f"Note over C,{lane}: {esc(f'{sid} · ↪ flow {step['flow']}{hand_txt}{gives} [{ev}]')}")
    elif "send" in step:
        body.append(f"C-){lane}: {esc(f'{sid} · send {step['send']}{hand_txt} [{ev}]')}")
    elif "receive" in step:
        body.append(f"{lane}-)C: {esc(f'{sid} · receive {step['receive']}{gives} [{ev}]')}")
    else:
        target = step["call"] if "call" in step else step["op"]
        body.append(f"C->>{lane}: {esc(f'{sid} · {target}{hand_txt} [{ev}]')}")
        status = expected_status(step)
        reply = f"{status}{gives}"
        successes = [a for a in as_list(step.get("on_success")) if isinstance(a, dict)]
        failures = [a for a in as_list(step.get("on_failure")) if isinstance(a, dict)]
        if not successes and not failures:
            body.append(f"{lane}-->>C: {esc(reply)}")
        else:
            branches: list[tuple[str, str]] = []
            for a in successes:
                cond = f"{status} · {when_text(a['when'])}" if a.get("when") else status
                branches.append((cond, f"{reply} · {action_text(a)}"))
            if not successes or all(a.get("when") for a in successes):
                branches.append((status, reply))
            for a in failures:
                branches.append((when_text(a.get("when")), action_text(a)))
            for n, (cond, text) in enumerate(branches):
                body.append(f"{'alt' if n == 0 else 'else'} {esc(cond)}")
                body.append(f"    {lane}-->>C: {esc(text)}")
            body.append("end")
    return [f"    rect {BAND[ev]}"] + [f"    {line}" for line in body] + ["    end"]


def sequence_diagram(flow: Flow) -> str:
    lanes = Lanes(flow)
    steps = [(s, lanes.of(s)) for s in flow.steps()]
    if not lanes.ids:
        lanes.of({})
    first = next(iter(lanes.ids.values()))
    lines = ["sequenceDiagram"] + lanes.header()
    deps = as_list(flow.data.get("depends_on"))
    if deps:
        lines.append(f"    Note over C,{first}: {esc('after flow ' + ', '.join(map(str, deps)))}")
    for step, lane in steps:
        lines += render_step(flow, step, lane)
    return "\n".join(lines)


def diagram_block(flow: Flow) -> str:
    return "\n".join([
        f"{DIAGRAM_BEGIN} flow={flow.id} · generated by {RENDERER}: edit the YAML above, "
        f"then re-run; do not edit this block -->",
        "```mermaid",
        sequence_diagram(flow),
        "```",
        DIAGRAM_END,
    ])


# --------------------------------------------------------------- index views

def node_ids(flows: list[Flow]) -> dict[str, str]:
    return {f.id: f"F{n}" for n, f in enumerate(flows, 1)}


def by_source(flows: list[Flow]) -> dict[Path, list[Flow]]:
    groups: dict[Path, list[Flow]] = {}
    for f in flows:
        groups.setdefault(f.source, []).append(f)
    return groups


def rel(path: Path, base: Path) -> str:
    try:
        return path.resolve().relative_to(base.resolve()).as_posix()
    except ValueError:
        import os
        return Path(os.path.relpath(path.resolve(), base.resolve())).as_posix()


def flow_graph(flows: list[Flow], base: Path) -> str:
    ids = node_ids(flows)
    lines = ["flowchart LR"]
    for g, (source, group) in enumerate(by_source(flows).items(), 1):
        lines.append(f'    subgraph G{g}["{esc(rel(source, base))}"]')
        for f in group:
            label = f.id + (f" · {f.data['summary']}" if f.data.get("summary") else "")
            lines.append(f'        {ids[f.id]}["{esc(label)}"]')
        lines.append("    end")
    missing: dict[str, str] = {}
    reqs: dict[str, str] = {}

    def target(flow_id: str) -> str:
        if flow_id in ids:
            return ids[flow_id]
        if flow_id not in missing:
            missing[flow_id] = f"M{len(missing) + 1}"
            lines.append(f'    {missing[flow_id]}["{esc(flow_id + " (not in map)")}"]:::missing')
        return missing[flow_id]

    for f in flows:
        for dep in as_list(f.data.get("depends_on")):
            lines.append(f"    {ids[f.id]} -->|depends on| {target(str(dep))}")
        for s in f.steps():
            if "flow" in s:
                lines.append(f"    {ids[f.id]} -->|{esc('step ' + str(s['id']))}| {target(str(s['flow']))}")
        for r in as_list(f.data.get("requires")):
            r = str(r)
            if r not in reqs:
                reqs[r] = f"R{len(reqs) + 1}"
                lines.append(f'    {reqs[r]}(["{esc(r)}"]):::requirement')
            lines.append(f"    {ids[f.id]} -.->|requires| {reqs[r]}")
    lines.append("    classDef missing fill:none,stroke:#cf222e,stroke-dasharray:4 3")
    lines.append("    classDef requirement fill:none,stroke:#808080")
    return "\n".join(lines)


def coverage_graph(flows: list[Flow], base: Path) -> str:
    ids = node_ids(flows)
    lines = ["flowchart LR"]
    for g, (source, group) in enumerate(by_source(flows).items(), 1):
        lines.append(f'    subgraph G{g}["{esc(rel(source, base))}"]')
        for f in group:
            label = f"{f.id} · weakest: {f.weakest()}"
            lines.append(f'        {ids[f.id]}["{esc(label)}"]:::{f.weakest().lower()}')
        lines.append("    end")
    for ev in EVIDENCE:
        lines.append(f"    classDef {ev.lower()} {NODE_STYLE[ev]}")
    return "\n".join(lines)


def coverage_table(flows: list[Flow], base: Path) -> str:
    rows = ["| Flow | Feature file | Steps | " + " | ".join(EVIDENCE) + " | Weakest | Checked |",
            "|---|---|---|" + "---|" * len(EVIDENCE) + "---|---|"]
    for f in sorted(flows, key=lambda f: (-EVIDENCE.index(f.weakest()), f.id)):
        counts = [sum(1 for s in f.steps() if f.evidence(s) == ev) for ev in EVIDENCE]
        link = rel(f.source, base)
        rows.append(f"| `{f.id}` | [{link}]({link}) | {len(f.steps())} | "
                    + " | ".join(str(c) for c in counts)
                    + f" | {f.weakest()} | {f.data.get('checked', '')} |")
    return "\n".join(rows)


def index_page(flows: list[Flow], index_path: Path) -> str:
    base = index_path.parent
    parts = [
        f"{GENERATED} flow-index by {RENDERER}: edit the flows in the feature files, then "
        f"re-run; do not edit this file -->",
        "# Usage flows",
        "",
        "Generated from every usage flow in the map. Each flow's own sequence diagram sits "
        "under its YAML in the feature file.",
        "",
    ]
    if not flows:
        return "\n".join(parts + ["No usage flows found.", ""])
    parts += [
        "## Flow graph",
        "",
        "Flows grouped by feature file. Solid arrows: a flow depends on, or calls as a step, "
        "another flow. Dotted arrows: data that must exist first. Red dashed: a flow that is "
        "referenced but not in the map.",
        "",
        "```mermaid", flow_graph(flows, base), "```",
        "",
        "## Evidence coverage",
        "",
        "Each flow is as strong as its weakest step: Verified (driven live) > Traced (cited "
        "code) > Inferred > Unknown.",
        "",
        "```mermaid", coverage_graph(flows, base), "```",
        "",
        coverage_table(flows, base),
        "",
    ]
    return "\n".join(parts)


# ------------------------------------------------------------- reading files

def load_flow(text: str, source: Path, line: int) -> Flow | None:
    try:
        data = yaml.safe_load(text)
    except yaml.YAMLError as e:
        raise FlowError(f"{source}:{line}: YAML does not parse: {e}") from e
    if not isinstance(data, dict) or not data or next(iter(data)) != "flow":
        return None
    flow = Flow(data, source, line)
    validate(flow)
    return flow


@dataclass
class Block:
    start: int  # index of the opening fence line
    end: int    # index of the closing fence line
    flow: Flow


def scan_markdown(lines: list[str], source: Path) -> list[Block]:
    """Top-level ```yaml blocks whose first key is `flow:`. Nested fences are skipped."""
    blocks = []
    i = 0
    while i < len(lines):
        m = FENCE.match(lines[i])
        if not m:
            i += 1
            continue
        fence, info = m.group(1), m.group(2).lower()
        j = i + 1
        while j < len(lines) and not (lines[j].startswith(fence[0] * len(fence))
                                      and lines[j].strip(fence[0] + " \t") == ""):
            j += 1
        if info in ("yaml", "yml") and j < len(lines):
            flow = load_flow("\n".join(lines[i + 1:j]), source, i + 2)
            if flow:
                blocks.append(Block(i, j, flow))
        i = j + 1
    return blocks


def render_markdown(text: str, source: Path) -> tuple[str, list[Flow]]:
    lines = text.split("\n")
    blocks = scan_markdown(lines, source)
    out: list[str] = []
    pos = 0
    for b in blocks:
        out += lines[pos:b.end + 1]
        k = b.end + 1
        while k < len(lines) and lines[k].strip() == "":
            k += 1
        if k < len(lines) and lines[k].startswith(DIAGRAM_BEGIN):
            e = k
            while e < len(lines) and lines[e].strip() != DIAGRAM_END:
                e += 1
            if e == len(lines):
                raise FlowError(f"{source}:{k + 1}: diagram block for flow {b.flow.id} "
                                f"has no closing {DIAGRAM_END}")
            pos = e + 1
        else:
            pos = b.end + 1
        out += ["", diagram_block(b.flow)]
        if pos < len(lines) and lines[pos].strip() != "":
            out.append("")
    out += lines[pos:]
    return "\n".join(out), [b.flow for b in blocks]


def render_sidecar(text: str, source: Path) -> tuple[str, list[Flow]]:
    flows = []
    line = 1
    for chunk in re.split(r"(?m)^---\s*$", text):
        if chunk.strip():
            flow = load_flow(chunk, source, line)
            if flow is None:
                raise FlowError(f"{source}:{line}: each YAML document must start with `flow:`")
            flows.append(flow)
        line += chunk.count("\n") + 1
    parts = [f"{GENERATED} flow diagrams for {source.name} by {RENDERER}: edit the YAML, then "
             f"re-run; do not edit this file -->", f"# Usage flows in {source.name}", ""]
    for f in flows:
        parts += [f"## {f.id}", ""]
        if f.data.get("summary"):
            parts += [str(f.data["summary"]), ""]
        parts += [diagram_block(f), ""]
    return "\n".join(parts), flows


def is_generated(path: Path) -> bool:
    try:
        with path.open(encoding="utf-8") as fh:
            return fh.readline().startswith(GENERATED)
    except OSError:
        return False


def find_inputs(paths: list[Path], index: Path | None) -> list[Path]:
    found: list[Path] = []
    for p in paths:
        candidates = sorted(p.rglob("*")) if p.is_dir() else [p]
        for c in candidates:
            if not c.is_file():
                continue
            if index and c.resolve() == index.resolve():
                continue
            if c.name.endswith((".flow.yaml", ".flow.yml")):
                found.append(c)
            elif c.suffix == ".md" and not is_generated(c):
                found.append(c)
    return list(dict.fromkeys(found))


def sidecar_output(path: Path) -> Path:
    return path.with_name(re.sub(r"\.flow\.ya?ml$", ".flow.md", path.name))


# ---------------------------------------------------------------------- main

def plan(paths: list[Path], index: Path | None) -> tuple[dict[Path, str], list[Flow]]:
    """Every file the renderer would write, with its full new content."""
    writes: dict[Path, str] = {}
    flows: list[Flow] = []
    for path in find_inputs(paths, index):
        text = path.read_text(encoding="utf-8")
        if path.suffix == ".md":
            new, found = render_markdown(text, path)
            if found:
                writes[path] = new
        else:
            new, found = render_sidecar(text, path)
            writes[sidecar_output(path)] = new
        flows += found
    seen: dict[str, Flow] = {}
    for f in flows:
        if f.id in seen:
            raise FlowError(f"flow id {f.id} is used twice: {seen[f.id].where} and {f.where}")
        seen[f.id] = f
    if index:
        writes[index] = index_page(flows, index)
    return writes, flows


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("paths", nargs="*", type=Path, default=[Path("docs/feature-map")],
                    help="feature files or folders (default: docs/feature-map)")
    ap.add_argument("--index", type=Path,
                    help="index page to write (default: flows.md in the first folder given)")
    ap.add_argument("--no-index", action="store_true", help="do not write the index page")
    ap.add_argument("--check", action="store_true",
                    help="write nothing; exit 1 if any generated output is missing or stale")
    args = ap.parse_args(argv)

    for p in args.paths:
        if not p.exists():
            print(f"render_flows: {p} does not exist", file=sys.stderr)
            return 2
    index = None
    if not args.no_index:
        index = args.index or next((p / "flows.md" for p in args.paths if p.is_dir()), None)

    try:
        writes, flows = plan(args.paths, index)
    except FlowError as e:
        print(f"render_flows: {e}", file=sys.stderr)
        return 2
    for f in flows:
        for w in f.warnings:
            print(f"render_flows: warning: {f.where} flow {f.id}: {w}", file=sys.stderr)

    stale = []
    for path, content in writes.items():
        current = path.read_text(encoding="utf-8") if path.exists() else None
        if current == content:
            continue
        stale.append(path)
        if not args.check:
            path.write_text(content, encoding="utf-8")

    if args.check:
        for path in stale:
            print(f"stale: {path} (re-run render_flows.py)")
        return 1 if stale else 0
    for path in stale:
        print(f"wrote {path}")
    print(f"{len(flows)} flow(s), {len(stale)} file(s) updated")
    return 0


if __name__ == "__main__":
    sys.exit(main())
