"""Filters used by hostwright roles (standard library only, so no extra collections are needed)."""
from __future__ import annotations

import ipaddress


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


class FilterModule:
    def filters(self):
        return {"in_any_cidr": in_any_cidr, "hw_port_map": hw_port_map, "hw_vault": hw_vault,
                "hw_first_port": hw_first_port, "hw_mount_for": hw_mount_for, "hw_free_gb": hw_free_gb}
