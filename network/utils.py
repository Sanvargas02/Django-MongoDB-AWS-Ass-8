import re
import time
from datetime import datetime, timezone

MAC_RE = re.compile(r'^([0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}$')

def normalize_mac(mac):
    return mac.lower()

def is_valid_mac(mac):
    return bool(MAC_RE.match(mac))

def mac_to_bytes(mac):
    return bytes(int(x,16) for x in mac.split(':'))

def eui64_from_mac(mac):
    # produce full EUI-64 interface ID, then produce IPv6 under 2001:db8::/64
    b = list(mac_to_bytes(mac))
    # toggle U/L bit (bit 1 in first byte)
    b[0] = b[0] ^ 0x02
    # insert ff:fe in the middle for EUI-64
    eui = b[:3] + [0xff, 0xfe] + b[3:]
    # format into hextets
    high = (eui[0] << 8) | eui[1]
    mid_high = (eui[2] << 8) | eui[3]
    mid_low = (eui[4] << 8) | eui[5]
    low = (eui[6] << 8) | eui[7]
    # produce address like 2001:db8::xxxx:xxxx:xxxx:xxxx
    iface = f"{high:04x}:{mid_high:04x}:{mid_low:04x}:{low:04x}"
    return f"2001:db8::{iface}"

def allocate_ipv4(mac, existing_leases, pool_start=10, pool_end=250):
    """
    existing_leases: dict mac -> ip
    We use 192.168.1.X (X from pool_start..pool_end)
    If mac already present, return same IP.
    """
    base = '192.168.1.'
    if mac in existing_leases:
        return existing_leases[mac]
    # find used numbers
    used = set()
    for ip in existing_leases.values():
        try:
            oct = int(ip.split('.')[-1])
            used.add(oct)
        except:
            pass
    for i in range(pool_start, pool_end+1):
        if i not in used:
            assigned = base + str(i)
            existing_leases[mac] = assigned
            return assigned
    raise RuntimeError("No IP left in pool")

def mac_sum_even(mac):
    b = mac_to_bytes(mac)
    s = sum(b)
    return s % 2 == 0

def now_iso():
    return datetime.now(timezone.utc).isoformat()

