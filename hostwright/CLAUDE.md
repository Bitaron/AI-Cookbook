# hostwright: notes for agents working on this code

- `lib/hostwright/cli.py` is the CLI (verbs); `lock.py` resolves image digests and Hugging Face commits; `util.py` holds the command recorder and hashing.
- `ansible/playbooks/` has four playbooks (preflight, site, verify, adopt); roles are in `roles/`. Every role must be idempotent and check-mode safe (see `skills/hostwright/reference/new-role.md`). Tag risky tasks `risk_*`; tag verify tasks `verify`. Every `reboot` task needs `include_role: kernel-guard` before it (enforced by `tests/test_kernel.py`).
- The plan hash covers the manifest, lock, inventory, vault, local and plugin roles, `ansible/` and the version. Changing a role invalidates existing plans on purpose.
- `hooks/approval-gate.py` is stdlib-only (runs with the system python3).
- Test: `python -m unittest discover -s tests -p 'test_*.py'`, then a full plan/apply/verify/idempotency run on `tests/vm/` (no GPU roles).
- Bump `VERSION` and `.claude-plugin/plugin.json` together.
