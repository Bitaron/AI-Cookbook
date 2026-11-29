"""Jinja tests used by hostwright roles."""
import ipaddress


def hw_contains_address(cidrs, address):
    """True if address is inside one of the CIDRs ('any' matches everything)."""
    if not address:
        return False
    ip = ipaddress.ip_address(str(address).strip())
    for c in cidrs or []:
        if str(c) in ("any", "0.0.0.0/0", "::/0") or ip in ipaddress.ip_network(str(c), strict=False):
            return True
    return False


class TestModule:
    def tests(self):
        return {"hw_contains_address": hw_contains_address}
