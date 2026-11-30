"""Filters used by hostwright roles (standard library only, so no extra collections are needed)."""
from __future__ import annotations

import ipaddress
import re


def in_any_cidr(address, cidrs):
    """True if address is inside one of the CIDRs ('any' matches everything)."""
    if not address:
        return False
    ip = ipaddress.ip_address(str(address).strip())
    for c in cidrs or []:
        if str(c) in ("any", "0.0.0.0/0", "::/0"):
            return True
        if ip in ipaddress.ip_network(str(c), strict=False):
            return True
    return False


def hw_port_map(services):
    """{host_port: container_port} for every published TCP/UDP port of every service."""
    out = {}
    for svc in (services or {}).values():
        for spec in (svc or {}).get("ports") or []:
            s = str(spec).split("/")[0]
            parts = s.split(":")
            host, container = int(parts[-2]), int(parts[-1])
            out[host] = container
    return out


def hw_vault(ref, vault):
    """'vault:key' -> the value from the host's vault dict."""
    key = str(ref).split(":", 1)[1]
    if not isinstance(vault, dict) or key not in vault:
        raise ValueError(f"secret '{key}' is not in vault/<host>.yml")
    return vault[key]


def hw_first_port(svc):
    ports = (svc or {}).get("ports") or []
    if not ports:
        return None
    return int(str(ports[0]).split("/")[0].split(":")[-2])


def hw_mount_for(mounts, path):
    """The ansible_mounts entry holding path (longest mount-point prefix)."""
    best = None
    p = str(path).rstrip("/") + "/"
    for m in mounts or []:
        mp = m.get("mount", "").rstrip("/") + "/"
        if p.startswith(mp) and (best is None or len(mp) > len(best.get("mount", "").rstrip("/") + "/")):
            best = m
    return best or {"mount": "/", "size_available": 0}


def hw_free_gb(path, mounts):
    return round(hw_mount_for(mounts, path).get("size_available", 0) / 1e9, 1)


# --------------------------------------------------------------------------- kernels
# Ubuntu splits one kernel over several packages. Booting a kernel whose image is installed without the rest
# (e.g. linux-modules-extra, which holds most network drivers) can leave a server off the network. These filters
# keep every kernel change named in the plan and stop a reboot onto a kernel nobody reviewed or that is incomplete.

_KERNEL_PKG = re.compile(r"^linux-(image|image-unsigned|modules|modules-extra)-(\d[^\s]*)$")
_KERNEL_PART = {"image": "image", "image-unsigned": "image", "modules": "modules", "modules-extra": "modules-extra"}


def _version_key(v):
    return [(0, int(x)) if x.isdigit() else (1, x) for x in re.split(r"(\d+)", str(v)) if x]


def hw_depends_version(apt_cache_depends, prefix):
    """From `apt-cache depends <pkg>` output, the version part of the first dependency named <prefix><version>.

    'linux-modules-nvidia-580-server-open-' finds which kernel Ubuntu built the driver's modules for;
    'linux-image-' on linux-image-generic finds which kernel the metapackage installs. '' if none.
    """
    pat = re.compile(r"^\s*\|?Depends:\s*" + re.escape(str(prefix)) + r"(\d\S*)\s*$")
    for line in str(apt_cache_depends or "").splitlines():
        m = pat.match(line)
        if m:
            return m.group(1)
    return ""


def hw_sim_kernels(apt_simulation):
    """Kernel versions an `apt-get -s install ...` would install (from its 'Inst linux-image-...' lines)."""
    out = set()
    for line in str(apt_simulation or "").splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[0] == "Inst":
            m = _KERNEL_PKG.match(parts[1])
            if m:
                out.add(m.group(2))
    return sorted(out, key=_version_key)


def hw_kernel_parts(packages):
    """{kernel version: sorted parts installed} from installed package names (image, modules, modules-extra)."""
    out = {}
    for name in packages or []:
        m = _KERNEL_PKG.match(str(name).strip())
        if m:
            out.setdefault(m.group(2), set()).add(_KERNEL_PART[m.group(1)])
    return {k: sorted(v) for k, v in out.items()}


def hw_boot_kernel(packages):
    """The kernel GRUB boots by default: the newest one with an installed image ('' if none)."""
    kernels = [k for k, parts in hw_kernel_parts(packages).items() if "image" in parts]
    return max(kernels, key=_version_key) if kernels else ""


def hw_kernel_missing(packages, kernel):
    """Packages kernel lacks that another installed kernel has (e.g. ['linux-modules-extra-6.8.0-151-generic'])."""
    parts = hw_kernel_parts(packages)
    wanted = {"image"} | {p for ps in parts.values() for p in ps}
    have = set(parts.get(str(kernel), []))
    return [f"linux-{p}-{kernel}" for p in sorted(wanted - have)]


def hw_reboot_problems(packages, running, planned=None):
    """Why rebooting now would be unsafe; [] if it is safe.

    packages: installed package names. running: the running kernel (ansible_kernel). planned: the kernel the
    approved plan named (or a list, or None if the plan changes no kernel). The host boots the newest installed
    kernel; that must be the running one or the planned one, and it must be complete.
    """
    if isinstance(planned, str):
        planned = [planned] if planned else []
    allowed = [str(running)] + [str(p) for p in (planned or []) if p]
    boot = hw_boot_kernel(packages)
    problems = []
    if not boot:
        return ["no installed kernel image found (dpkg lists no linux-image-<version>)"]
    if boot not in allowed:
        problems.append(f"the host would boot kernel {boot}, but the approved plan names "
                        f"{' or '.join(allowed[1:]) or 'no kernel change'} (running: {running}). "
                        f"Something installed a kernel the plan did not show.")
    missing = hw_kernel_missing(packages, boot)
    if missing:
        problems.append(f"kernel {boot} is incomplete: {', '.join(missing)} not installed, so it may boot without "
                        f"drivers the running kernel has (network cards among them).")
    return problems


class FilterModule:
    def filters(self):
        return {"in_any_cidr": in_any_cidr, "hw_port_map": hw_port_map, "hw_vault": hw_vault,
                "hw_first_port": hw_first_port, "hw_mount_for": hw_mount_for, "hw_free_gb": hw_free_gb,
                "hw_depends_version": hw_depends_version, "hw_sim_kernels": hw_sim_kernels,
                "hw_kernel_parts": hw_kernel_parts, "hw_boot_kernel": hw_boot_kernel,
                "hw_kernel_missing": hw_kernel_missing, "hw_reboot_problems": hw_reboot_problems}
