"""Fast tests that need no server: filters, image parsing, manifest schema, approval hook.
Run: <hostwright venv>/bin/python -m unittest discover -s tests -v   (from the hostwright folder)
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "lib"))
os.environ.setdefault("HOSTWRIGHT_ROOT", str(ROOT))

import hostwright as _pkg  # noqa: E402,F401
from hostwright import lock  # noqa: E402
import importlib.util  # noqa: E402

spec = importlib.util.spec_from_file_location("hwfilters", ROOT / "ansible/filter_plugins/hostwright.py")
filters = importlib.util.module_from_spec(spec)
spec.loader.exec_module(filters)


class Filters(unittest.TestCase):
    def test_cidr(self):
        self.assertTrue(filters.in_any_cidr("10.0.2.2", ["10.0.2.2/32"]))
        self.assertTrue(filters.in_any_cidr("10.10.3.7", ["192.0.2.0/24", "10.10.0.0/16"]))
        self.assertFalse(filters.in_any_cidr("10.0.2.2", ["192.0.2.0/24"]))
        self.assertTrue(filters.in_any_cidr("203.0.113.9", ["any"]))

    def test_port_map(self):
        svcs = {"a": {"ports": ["8000:80", "127.0.0.1:9000:9001/udp"]}, "b": {}}
        self.assertEqual(filters.hw_port_map(svcs), {8000: 80, 9000: 9001})

    def test_mount_for(self):
        mounts = [{"mount": "/", "size_available": 1}, {"mount": "/srv", "size_available": 2}]
        self.assertEqual(filters.hw_mount_for(mounts, "/srv/models/x")["mount"], "/srv")
        self.assertEqual(filters.hw_mount_for(mounts, "/srvx")["mount"], "/")


class Images(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(lock.parse_image("vllm/vllm-openai:v0.29.0"), ("registry-1.docker.io", "vllm/vllm-openai", "v0.29.0"))
        self.assertEqual(lock.parse_image("nginx:1.27"), ("registry-1.docker.io", "library/nginx", "1.27"))
        self.assertEqual(lock.parse_image("ghcr.io/a/b:1"), ("ghcr.io", "a/b", "1"))
        self.assertEqual(lock.parse_image("localhost:5000/x:2"), ("localhost:5000", "x", "2"))

    def test_rejects_latest_and_digests(self):
        for bad in ("nginx", "nginx:latest", "nginx@sha256:abc"):
            with self.assertRaises(lock.HostwrightError):
                lock.parse_image(bad)


class Schema(unittest.TestCase):
    def test_examples_are_valid(self):
        import jsonschema
        import yaml
        schema = json.loads((ROOT / "schema/manifest.schema.json").read_text())
        files = list((ROOT / "templates/infra/servers").glob("*.yml")) + list((ROOT / "tests/infra/servers").glob("*.yml"))
        self.assertTrue(files)
        for f in files:
            if f.name.endswith((".lock.yml", ".facts.yml")):
                continue
            jsonschema.validate(yaml.safe_load(f.read_text()), schema)

    def test_rejects_unknown_keys(self):
        import jsonschema
        schema = json.loads((ROOT / "schema/manifest.schema.json").read_text())
        with self.assertRaises(jsonschema.ValidationError):
            jsonschema.validate({"host": "a", "os": "ubuntu-24.04", "runtime": "docker", "throwway": True}, schema)


class Hook(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        d = Path(self.tmp.name)
        (d / "servers").mkdir()
        (d / "inventory.yml").write_text("all:\n  hosts:\n    web-01:\n      ansible_host: 192.0.2.10\n")
        (d / "servers/web-01.yml").write_text("host: web-01\nthrowaway: false\n")
        subprocess.run(["git", "init", "-q", str(d)], check=True)
        subprocess.run(["git", "-C", str(d), "-c", "user.name=t", "-c", "user.email=t@t", "add", "-A"], check=True)
        subprocess.run(["git", "-C", str(d), "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "i"], check=True)
        self.dir = d

    def tearDown(self):
        self.tmp.cleanup()

    def decide(self, cmd):
        r = subprocess.run([sys.executable, "-I", str(ROOT / "hooks/approval-gate.py")],
                           input=json.dumps({"tool_name": "Bash", "tool_input": {"command": cmd}, "cwd": str(self.dir)}),
                           capture_output=True, text=True, check=True)
        return json.loads(r.stdout)["hookSpecificOutput"]["permissionDecision"] if r.stdout.strip() else None

    def test_apply_on_real_host_asks(self):
        self.assertEqual(self.decide("hostwright apply web-01 --approve"), "ask")
        self.assertEqual(self.decide("/p/bin/hostwright resume web-01"), "ask")

    def test_uncommitted_throwaway_still_asks(self):
        (self.dir / "servers/web-01.yml").write_text("host: web-01\nthrowaway: true\n")
        self.assertEqual(self.decide("hostwright apply web-01"), "ask")

    def test_committed_throwaway_passes(self):
        (self.dir / "servers/web-01.yml").write_text("host: web-01\nthrowaway: true\n")
        subprocess.run(["git", "-C", str(self.dir), "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qam", "t"], check=True)
        self.assertIsNone(self.decide("hostwright apply web-01"))

    def test_raw_ansible_denied(self):
        self.assertEqual(self.decide("ansible-playbook site.yml"), "deny")
        self.assertEqual(self.decide("ansible web-01 -m shell -a id"), "deny")
        self.assertEqual(self.decide("ansible-vault view vault/web-01.yml"), "deny")
        self.assertIsNone(self.decide("ansible-inventory --list"))

    def test_ssh_to_managed_host_asks(self):
        self.assertEqual(self.decide("ssh admin@192.0.2.10 sudo reboot"), "ask")
        self.assertEqual(self.decide("ssh web-01 uptime"), "ask")
        self.assertIsNone(self.decide("ssh other uptime"))
        self.assertIsNone(self.decide("hostwright plan web-01"))


if __name__ == "__main__":
    unittest.main()
