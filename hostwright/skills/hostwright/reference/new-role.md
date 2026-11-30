# Adding a role for software hostwright doesn't know yet

A deploy run never improvises install steps. New software gets a role first, as its own change:

1. **Where:** generic software (names nothing about the user's company or network) goes to the plugin's `roles/` in the AI-Cookbook repo; company-specific roles go to the infra folder's `roles/`.
2. **Shape:** `tasks/main.yml` (idempotent; check-mode safe: guard commands with `when: not ansible_check_mode` and add a `debug` with `changed_when: true` that says what would happen), `tasks/verify.yml` (fast checks tagged `verify`), `defaults/main.yml`. Read options from `hw_role_vars`. Tag risky tasks `risk_lockout`, `risk_reboot`, `risk_restart` or `risk_remove`. Mark secret-handling tasks `no_log: true`. Hold packages that must change only through a plan. **Kernels:** a step that can install a kernel (a driver, `ubuntu-drivers`, a metapackage) must make the kernel change its own planned step (tag the task that records the target kernel `hw_kernel_change`), simulate other installs with `apt-get -s` and fail if they bring a kernel (`hw_sim_kernels`), and every `reboot` must come after `include_role: kernel-guard`; `tests/test_kernel.py` fails otherwise.
3. **Test** on a throwaway host (the plugin's `tests/vm/` boots an Ubuntu 26.04 VM, or 24.04 with `HW_TEST_RELEASE=noble`): plan, apply, apply again (must report zero changes), verify.
4. **Review:** the user reviews and merges the role. Only then can a manifest use it.
