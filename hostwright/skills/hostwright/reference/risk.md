# Risk flags in a plan

A plan lists every task that would change. Tasks carry tags; changed tasks with these tags become flags:

| Flag | Meaning | What to tell the user |
|---|---|---|
| `⚠ RISK: lockout over SSH` | driver, kernel (the plan names the old and new kernel), kernel module, initramfs or firewall change | If it goes wrong the host may stop answering over SSH. The firewall has an automatic 3-minute safety net; a broken driver/boot does not. Make sure someone can reach the console if needed. |
| `⚠ RISK: the host reboots` | the NVIDIA module can't load without a reboot, usually because the driver's prebuilt modules need a newer kernel | Running services stop for a few minutes. |
| `⚠ REMOVE` | something hostwright deployed earlier (a service, a firewall rule) is removed because it left the manifest | Confirm the removal is intended. hostwright never removes what it didn't deploy. |
| `service restart` | a container or Docker restarts | Brief downtime of that service. |

Other plan sections:
- **Kernel:** the kernel the host runs after this plan (`old -> new`, or no change). Apply refuses a different kernel than the plan named (Ubuntu's archive can move between plan and apply), the NVIDIA driver install is simulated first and must not bring a kernel of its own, and `kernel-guard` runs before every reboot: it refuses to boot a kernel the plan didn't name or one missing packages the running kernel has (e.g. `linux-modules-extra`, which holds network drivers).
- **Drift:** nothing changed in git since the last apply, but the dry run finds changes: someone changed the server outside hostwright. Point to `sudo ausearch --input-logs -k hostwright-exec -i` on the host and ask the user how to proceed (usually: apply to restore the manifest state).
- **Human steps:** Secure Boot is on and the driver changes. The run may pause for MOK enrolment at the console.
- **Version changes:** the lock diff (image digests, model commits). For an update this is the change to review.
