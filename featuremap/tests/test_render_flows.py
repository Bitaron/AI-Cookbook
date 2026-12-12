"""Tests for scripts/render_flows.py. Run: python3 -m unittest discover -s tests"""

import io
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import render_flows as rf  # noqa: E402

FIXTURES = HERE / "fixtures" / "map"
EXPECTED = HERE / "fixtures" / "expected"


def run(*args):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = rf.main([str(a) for a in args])
    return code, out.getvalue(), err.getvalue()


class MapTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.map = self.tmp / "map"
        shutil.copytree(FIXTURES, self.map)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def write(self, name, text):
        (self.map / name).write_text(text, encoding="utf-8")


class RenderTest(MapTest):
    def test_matches_golden_output(self):
        code, _, _ = run(self.map)
        self.assertEqual(code, 0)
        for name in ("notes.md", "archive.md", "accounts.flow.md", "flows.md"):
            with self.subTest(name=name):
                self.assertEqual((self.map / name).read_text(), (EXPECTED / name).read_text())

    def test_second_render_changes_nothing(self):
        run(self.map)
        code, out, _ = run(self.map)
        self.assertEqual(code, 0)
        self.assertIn("0 file(s) updated", out)

    def test_quoted_example_inside_longer_fence_is_not_a_flow(self):
        run(self.map)
        self.assertNotIn("not-a-real-flow", (self.map / "flows.md").read_text())

    def test_warnings_name_the_problem(self):
        _, _, err = run(self.map)
        self.assertIn("$inputs.email is used but not declared", err)
        self.assertIn("step notify: no `evidence:`", err)

    def test_no_index(self):
        run(self.map, "--no-index")
        self.assertFalse((self.map / "flows.md").exists())


class CheckTest(MapTest):
    def test_fresh_map_is_stale_and_check_writes_nothing(self):
        before = (self.map / "notes.md").read_text()
        code, out, _ = run(self.map, "--check")
        self.assertEqual(code, 1)
        self.assertIn("notes.md", out)
        self.assertEqual((self.map / "notes.md").read_text(), before)

    def test_rendered_map_passes(self):
        run(self.map)
        self.assertEqual(run(self.map, "--check")[0], 0)

    def test_flow_edit_makes_diagram_stale(self):
        run(self.map)
        notes = self.map / "notes.md"
        notes.write_text(notes.read_text().replace("evidence: Inferred", "evidence: Verified"))
        code, out, _ = run(self.map, "--check")
        self.assertEqual(code, 1)
        self.assertIn("notes.md", out)
        self.assertIn("flows.md", out)  # the coverage view changes too

    def test_hand_edit_of_diagram_is_caught(self):
        run(self.map)
        notes = self.map / "notes.md"
        notes.write_text(notes.read_text().replace("S1-->>C: 200 · token", "S1-->>C: 200"))
        self.assertEqual(run(self.map, "--check")[0], 1)
        run(self.map)
        self.assertIn("S1-->>C: 200 · token", notes.read_text())

    def test_yaml_comment_does_not_make_diagram_stale(self):
        run(self.map)
        notes = self.map / "notes.md"
        notes.write_text(notes.read_text().replace("flow: create-and-share-note",
                                                   "flow: create-and-share-note  # hi"))
        self.assertEqual(run(self.map, "--check")[0], 0)


class ErrorTest(MapTest):
    def flow_file(self, steps):
        self.write("bad.md", f"```yaml\nflow: bad\nsteps:\n{steps}\n```\n")
        return run(self.map, "--check")

    def test_duplicate_step_id(self):
        code, _, err = self.flow_file("  - {id: a, op: x}\n  - {id: a, op: y}")
        self.assertEqual(code, 2)
        self.assertIn("two steps with id a", err)

    def test_step_needs_exactly_one_target(self):
        code, _, err = self.flow_file("  - {id: a, op: x, call: GET /x}")
        self.assertEqual(code, 2)
        self.assertIn("exactly one of", err)

    def test_duplicate_flow_id_across_files(self):
        self.write("dup.md", "```yaml\nflow: register\nsteps:\n  - {id: a, op: x}\n```\n")
        code, _, err = run(self.map)
        self.assertEqual(code, 2)
        self.assertIn("flow id register is used twice", err)

    def test_forward_step_reference_warns(self):
        _, _, err = self.flow_file(
            "  - {id: a, op: x, with: {path.id: $steps.b.outputs.id}}\n  - {id: b, op: y}")
        self.assertIn("refers to $steps.b, which is not an earlier step", err)

    def test_unclosed_diagram_block(self):
        self.write("bad.md", "```yaml\nflow: bad\nsteps:\n  - {id: a, op: x}\n```\n\n"
                             f"{rf.DIAGRAM_BEGIN} flow=bad -->\n```mermaid\n```\n")
        code, _, err = run(self.map)
        self.assertEqual(code, 2)
        self.assertIn("no closing", err)


class LabelTest(unittest.TestCase):
    def test_escape_is_single_pass(self):
        self.assertEqual(rf.esc('a#b; <c> "d"'), "a#35;b#59; #lt;c#gt; #quot;d#quot;")

    def test_handoff_strips_location_prefix(self):
        step = {"with": {"header.Authorization": "Bearer {$steps.login.outputs.token}",
                         "body.title": "x", "path.id": "$inputs.id"}}
        self.assertEqual(rf.handoffs(step), ["Authorization ← login.token"])

    def test_retry_and_goto_text(self):
        self.assertEqual(rf.action_text({"retry": {"after": 2, "limit": 5}}), "retry ≤5 after 2s")
        self.assertEqual(rf.action_text({"goto": "login"}), "→ login")
        self.assertEqual(rf.action_text({"end": True}), "end")


if __name__ == "__main__":
    unittest.main()
