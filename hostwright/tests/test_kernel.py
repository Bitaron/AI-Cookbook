"""The unplanned-kernel incident, as tests.

What happened on a 24.04 GPU host running 6.8.0-139: the plan said only "Install NVIDIA driver 580-server-open".
`ubuntu-drivers install` pulled in linux-image-6.8.0-151-generic and linux-modules-6.8.0-151-generic (Ubuntu builds
the driver's prebuilt modules for the newest kernel only) but not linux-modules-extra-6.8.0-151-generic, which holds
most network drivers. The reboot to load the driver booted 6.8.0-151, a kernel no plan had shown.

These tests pin the guards that stop that: the plan names the kernel change, apply refuses another kernel, the driver
install is simulated and must bring no kernel of its own, and no role reboots without kernel-guard.

Run: <hostwright venv>/bin/python -m unittest discover -s tests -v   (from the hostwright folder)
The Ansible tests need the tooling venv (`hostwright setup`) and are skipped without it.
"""
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "lib"))
os.environ.setdefault("HOSTWRIGHT_ROOT", str(ROOT))

spec = importlib.util.spec_from_file_location("hwfilters_k", ROOT / "ansible/filter_plugins/hostwright.py")
filters = importlib.util.module_from_spec(spec)
spec.loader.exec_module(filters)

OLD, NEW, NEWER = "6.8.0-139-generic", "6.8.0-151-generic", "6.8.0-152-generic"
BRANCH = "580-server-open"


def complete(k):
    return [f"linux-image-{k}", f"linux-modules-{k}", f"linux-modules-extra-{k}"]


# dpkg's installed linux-image-*/linux-modules-* after the first apply on the incident host
INCIDENT_PKGS = complete(OLD) + [f"linux-image-{NEW}", f"linux-modules-{NEW}",
                                 f"linux-modules-nvidia-{BRANCH}-{NEW}", f"linux-modules-nvidia-{BRANCH}-generic",
                                 "linux-image-generic"]

MODS_DEPENDS = f"""linux-modules-nvidia-{BRANCH}-generic
  Depends: linux-modules-nvidia-{BRANCH}-{NEW}
  Depends: nvidia-kernel-common-580-server
"""
META_DEPENDS = f"""linux-image-generic
  Depends: linux-image-{NEW}
  Depends: linux-modules-extra-{NEW}
  Depends: linux-firmware
  Depends: intel-microcode
"""
# `apt-get -s install linux-modules-nvidia-<branch>-generic nvidia-headless-no-dkms-<branch> ...` on 6.8.0-139
SIM_PULLS_KERNEL = f"""NOTE: This is only a simulation!
      apt-get needs root privileges for real execution.
The following NEW packages will be installed:
  linux-image-{NEW} linux-modules-{NEW} linux-modules-nvidia-{BRANCH}-{NEW}
Inst linux-modules-{NEW} (6.8.0-151.161 Ubuntu:24.04/noble-updates [amd64])
Inst linux-image-{NEW} (6.8.0-151.161 Ubuntu:24.04/noble-updates [amd64])
Inst linux-modules-nvidia-{BRANCH}-{NEW} (6.8.0-151.161 Ubuntu:24.04/noble-updates [amd64])
Inst nvidia-headless-no-dkms-{BRANCH} (580.95.05-0ubuntu0.24.04.2 Ubuntu:24.04/noble-updates [amd64])
Conf linux-modules-{NEW} (6.8.0-151.161 Ubuntu:24.04/noble-updates [amd64])
Conf linux-image-{NEW} (6.8.0-151.161 Ubuntu:24.04/noble-updates [amd64])
"""
SIM_NO_KERNEL = f"""Inst linux-modules-nvidia-{BRANCH}-{NEW} (6.8.0-151.161 Ubuntu:24.04/noble-updates [amd64])
Inst nvidia-headless-no-dkms-{BRANCH} (580.95.05-0ubuntu0.24.04.2 Ubuntu:24.04/noble-updates [amd64])
"""


class KernelFilters(unittest.TestCase):
    def test_finds_kernel_the_driver_modules_need(self):
        self.assertEqual(filters.hw_depends_version(MODS_DEPENDS, f"linux-modules-nvidia-{BRANCH}-"), NEW)
        self.assertEqual(filters.hw_depends_version(META_DEPENDS, "linux-image-"), NEW)
        self.assertEqual(filters.hw_depends_version("", "linux-image-"), "")
        self.assertEqual(filters.hw_depends_version("W: Unable to locate package x", "linux-image-"), "")

    def test_simulation_shows_the_hidden_kernel(self):
        self.assertEqual(filters.hw_sim_kernels(SIM_PULLS_KERNEL), [NEW])  # nvidia module package is not a kernel
        self.assertEqual(filters.hw_sim_kernels(SIM_NO_KERNEL), [])

    def test_boot_kernel_is_newest_by_version_not_text(self):
        pkgs = complete("6.8.0-99-generic") + complete("6.8.0-139-generic")
        self.assertEqual(filters.hw_boot_kernel(pkgs), "6.8.0-139-generic")
        self.assertEqual(filters.hw_boot_kernel(INCIDENT_PKGS), NEW)

    def test_incident_kernel_is_incomplete(self):
        self.assertEqual(filters.hw_kernel_missing(INCIDENT_PKGS, NEW), [f"linux-modules-extra-{NEW}"])
        self.assertEqual(filters.hw_kernel_missing(INCIDENT_PKGS, OLD), [])

    def test_incident_reboot_is_refused(self):
        """The exact state before the reboot that booted 6.8.0-151: two reasons to refuse."""
        problems = filters.hw_reboot_problems(INCIDENT_PKGS, OLD, "")
        self.assertEqual(len(problems), 2, problems)
        self.assertIn(f"would boot kernel {NEW}", problems[0])
        self.assertIn("no kernel change", problems[0])
        self.assertIn(f"linux-modules-extra-{NEW}", problems[1])

    def test_planned_but_incomplete_kernel_is_refused(self):
        problems = filters.hw_reboot_problems(INCIDENT_PKGS, OLD, NEW)
        self.assertEqual(len(problems), 1, problems)
        self.assertIn("incomplete", problems[0])

    def test_planned_complete_kernel_reboots(self):
        pkgs = complete(OLD) + complete(NEW)
        self.assertEqual(filters.hw_reboot_problems(pkgs, OLD, NEW), [])

    def test_kernel_newer_than_planned_is_refused(self):
        """The archive moved between plan (151) and apply (152)."""
        pkgs = complete(OLD) + complete(NEW) + complete(NEWER)
        problems = filters.hw_reboot_problems(pkgs, OLD, NEW)
        self.assertEqual(len(problems), 1, problems)
        self.assertIn(f"would boot kernel {NEWER}", problems[0])

    def test_reboot_on_same_kernel_is_fine(self):
        self.assertEqual(filters.hw_reboot_problems(complete(OLD), OLD, ""), [])
        self.assertEqual(filters.hw_reboot_problems(complete(OLD), OLD, None), [])

    def test_release_without_modules_extra_is_not_flagged(self):
        """Only parts another installed kernel has are required (some releases ship no linux-modules-extra)."""
        pkgs = [f"linux-image-{OLD}", f"linux-modules-{OLD}", f"linux-image-{NEW}", f"linux-modules-{NEW}"]
        self.assertEqual(filters.hw_reboot_problems(pkgs, OLD, NEW), [])


class PlanRecordsKernel(unittest.TestCase):
    def test_planned_kernel_from_dry_run(self):
        from hostwright import cli
        tasks = [{"task": "Kernel this plan moves to", "tags": ["hw_kernel_change"], "msg": NEW, "skipped": False},
                 {"task": "other", "tags": [], "msg": "x"}]
        self.assertEqual(cli.planned_kernel(tasks), NEW)
        self.assertEqual(cli.planned_kernel([{"task": "Kernel this plan moves to", "tags": ["hw_kernel_change"],
                                              "skipped": True}]), "")
        self.assertEqual(cli.planned_kernel([]), "")

    def test_apply_passes_the_planned_kernel(self):
        src = (ROOT / "lib/hostwright/cli.py").read_text()
        self.assertIn('"planned_kernel": plan.get("kernel")', src)
        self.assertIn('"kernel": kernel', src)


def role_tasks(role: str) -> list[dict]:
    return yaml.safe_load((ROOT / "roles" / role / "tasks/main.yml").read_text())


def index_of(tasks, pred) -> int:
    for i, t in enumerate(tasks):
        if pred(t):
            return i
    return -1


class RoleWiring(unittest.TestCase):
    """Order matters: a guard after the step it guards protects nothing."""

    def test_every_reboot_in_every_role_is_guarded(self):
        for f in sorted((ROOT / "roles").glob("*/tasks/*.yml")):
            tasks = yaml.safe_load(f.read_text()) or []
            for i, t in enumerate(tasks):
                if "ansible.builtin.reboot" in t or "reboot" in t:
                    before = tasks[:i]
                    guarded = any((b.get("ansible.builtin.include_role") or {}).get("name") == "kernel-guard"
                                  for b in before)
                    self.assertTrue(guarded, f"{f.relative_to(ROOT)}: '{t.get('name')}' reboots without kernel-guard before it")

    def test_driver_install_is_preceded_by_kernel_step_and_simulation(self):
        tasks = role_tasks("nvidia-driver")
        install = index_of(tasks, lambda t: "ubuntu-drivers install" in str(t.get("ansible.builtin.command", "")))
        kernel = index_of(tasks, lambda t: "linux-generic" in str((t.get("ansible.builtin.apt") or {}).get("name", "")))
        sim = index_of(tasks, lambda t: "apt-get -s install" in str(t.get("ansible.builtin.command", "")))
        sim_assert = index_of(tasks, lambda t: "hw_sim_kernels" in str((t.get("ansible.builtin.assert") or {}).get("that", "")))
        plan_check = index_of(tasks, lambda t: "planned_kernel" in str((t.get("ansible.builtin.assert") or {}).get("that", "")))
        for name, i in (("install", install), ("kernel step", kernel), ("simulation", sim),
                        ("simulation check", sim_assert), ("planned-kernel check", plan_check)):
            self.assertGreaterEqual(i, 0, f"nvidia-driver has no {name} task")
        self.assertLess(plan_check, kernel)
        self.assertLess(kernel, sim)
        self.assertLess(sim, sim_assert)
        self.assertLess(sim_assert, install)

    def test_kernel_step_is_flagged_and_named_in_the_plan(self):
        tasks = role_tasks("nvidia-driver")
        k = tasks[index_of(tasks, lambda t: "linux-generic" in str((t.get("ansible.builtin.apt") or {}).get("name", "")))]
        self.assertIn("risk_lockout", k["tags"])
        self.assertIn("risk_reboot", k["tags"])
        self.assertIn("->", k["name"])
        rec = [t for t in tasks if "hw_kernel_change" in (t.get("tags") or [])]
        self.assertEqual(len(rec), 1)


# --------------------------------------------------------------------------- real Ansible runs

def ansible_playbook() -> str | None:
    version = (ROOT / "VERSION").read_text().strip()
    venv = Path(os.environ.get("HOSTWRIGHT_VENV") or
                Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share") / "hostwright" / f"venv-{version}")
    p = venv / "bin/ansible-playbook"
    return str(p) if p.exists() else None


@unittest.skipUnless(ansible_playbook(), "hostwright tooling venv not installed (run: hostwright setup)")
class AnsibleGuards(unittest.TestCase):
    """Runs the roles' real tasks on localhost with the server's command output faked as variables."""

    def run_play(self, tasks: list, extra_vars: dict) -> subprocess.CompletedProcess:
        with tempfile.TemporaryDirectory() as d:
            play = [{"hosts": "localhost", "connection": "local", "gather_facts": False, "tasks": tasks}]
            (Path(d) / "play.yml").write_text(yaml.safe_dump(play, sort_keys=False))
            (Path(d) / "vars.json").write_text(json.dumps(extra_vars))
            env = {**os.environ, "ANSIBLE_CONFIG": str(ROOT / "ansible/ansible.cfg"),
                   "ANSIBLE_ROLES_PATH": str(ROOT / "roles"),
                   "ANSIBLE_FILTER_PLUGINS": str(ROOT / "ansible/filter_plugins"),
                   "ANSIBLE_TEST_PLUGINS": str(ROOT / "ansible/test_plugins"),
                   "ANSIBLE_NOCOLOR": "1", "ANSIBLE_LOCALHOST_WARNING": "0", "ANSIBLE_INVENTORY_UNPARSED_WARNING": "0"}
            return subprocess.run([ansible_playbook(), "-i", "localhost,", str(Path(d) / "play.yml"),
                                   "-e", f"@{Path(d) / 'vars.json'}"], capture_output=True, text=True, env=env, timeout=180)

    # kernel-guard -----------------------------------------------------------
    def guard(self, packages, running, planned):
        return self.run_play([{"ansible.builtin.include_role": {"name": "kernel-guard"}}],
                             {"kernel_guard_packages": packages, "kernel_guard_kernel": running,
                              "kernel_guard_planned": planned})

    def test_guard_refuses_the_incident_reboot(self):
        r = self.guard(INCIDENT_PKGS, OLD, "")
        self.assertNotEqual(r.returncode, 0, r.stdout)
        self.assertIn("Not rebooting", r.stdout)
        self.assertIn(f"linux-modules-extra-{NEW}", r.stdout)

    def test_guard_allows_the_planned_complete_kernel(self):
        r = self.guard(complete(OLD) + complete(NEW), OLD, NEW)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    # nvidia-driver's own guard tasks, with apt output faked ---------------
    GUARD_TASKS = ("Work out the kernel change", "Ubuntu has prebuilt modules for this driver branch",
                   "Kernel and driver modules line up", "The kernel is the one the approved plan named",
                   "The driver install changes no kernel beyond the planned one")

    def nvidia(self, *, running=OLD, mods=MODS_DEPENDS, meta=META_DEPENDS, pkgs=None, sim=SIM_NO_KERNEL,
               planned=None, check_mode=False):
        tasks = [t for t in role_tasks("nvidia-driver") if t.get("name") in self.GUARD_TASKS]
        self.assertEqual(len(tasks), len(self.GUARD_TASKS))
        if check_mode:
            for t in tasks:
                t["vars"] = {**t.get("vars", {}), "ansible_check_mode": True}
        v = {"ansible_kernel": running, "nvidia_branch": BRANCH, "nvidia_pkg": {"rc": 1},
             "nvidia_kmods_deps": {"stdout": mods}, "nvidia_kmeta_deps": {"stdout": meta},
             "nvidia_kpkgs": {"stdout_lines": pkgs if pkgs is not None else complete(running)},
             "nvidia_sim": {"stdout": sim}, "ansible_distribution_version": "24.04",
             "hostwright": {} if planned is None else {"planned_kernel": planned}}
        return self.run_play(tasks, v)

    def test_driver_install_that_brings_a_kernel_is_refused(self):
        """The incident's driver step: the plan named no kernel change, the install would add 6.8.0-151."""
        r = self.nvidia(running=NEW, mods=MODS_DEPENDS, sim=SIM_PULLS_KERNEL.replace(NEW, NEWER))
        self.assertNotEqual(r.returncode, 0, r.stdout)
        self.assertIn(f"would also install kernel {NEWER}", r.stdout)

    def test_planned_kernel_change_passes(self):
        r = self.nvidia(planned=NEW)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_apply_refuses_a_kernel_the_plan_did_not_name(self):
        r = self.nvidia(planned="")  # plan was made when no kernel change was needed
        self.assertNotEqual(r.returncode, 0, r.stdout)
        self.assertIn("changes no kernel", r.stdout)
        r = self.nvidia(planned=NEW, mods=MODS_DEPENDS.replace(NEW, NEWER), meta=META_DEPENDS.replace(NEW, NEWER))
        self.assertNotEqual(r.returncode, 0, r.stdout)
        self.assertIn("archive moved", r.stdout)

    def test_resume_after_reboot_on_planned_kernel_passes(self):
        r = self.nvidia(running=NEW, planned=NEW)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_metapackage_on_another_kernel_is_refused(self):
        r = self.nvidia(planned=NEW, meta=META_DEPENDS.replace(NEW, NEWER))
        self.assertNotEqual(r.returncode, 0, r.stdout)
        self.assertIn("mid-update", r.stdout)

    def test_dry_run_passes_without_planned_kernel(self):
        r = self.nvidia(check_mode=True, sim=SIM_PULLS_KERNEL)  # simulation before the kernel step: 151 is planned
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
