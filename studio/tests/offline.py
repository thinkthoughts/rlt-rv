#!/usr/bin/env python3
"""Run a command in a network namespace that has nothing but its own loopback interface.

    unshare -rn python3 offline.py COMMAND...
"""

import fcntl
import os
import socket
import struct
import sys

with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
    flags = struct.unpack("16sh", fcntl.ioctl(s, 0x8913, struct.pack("16sh", b"lo", 0)))[1]  # SIOCGIFFLAGS
    fcntl.ioctl(s, 0x8914, struct.pack("16sh", b"lo", flags | 1))  # SIOCSIFFLAGS, IFF_UP
names = sorted(n for _, n in socket.if_nameindex())
if [n for n in names if n != "lo" and open(f"/sys/class/net/{n}/operstate").read().strip() == "up"]:
    sys.exit(f"offline: other interfaces are up: {names}")
with socket.socket() as s:
    s.settimeout(2)
    try:
        s.connect(("1.1.1.1", 443))
    except OSError:
        pass
    else:
        sys.exit("offline: another host is reachable")
os.execvp(sys.argv[1], sys.argv[1:])
