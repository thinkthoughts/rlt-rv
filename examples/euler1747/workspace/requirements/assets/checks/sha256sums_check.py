#!/usr/bin/env python3
"""Verify every entry of DIR/SHA256SUMS against the files in DIR, and that DIR holds
no unlisted files. Usage: sha256sums_check.py DIR   Output ends with 'RESULT PASS|FAIL'."""
import hashlib
import os
import sys

root = sys.argv[1]
listed = {}
with open(os.path.join(root, "SHA256SUMS"), encoding="utf-8") as fh:
    for line in fh:
        if line.strip():
            digest, name = line.rstrip("\n").split(None, 1)
            listed[name.lstrip("*")] = digest
bad = []
for name, digest in sorted(listed.items()):
    with open(os.path.join(root, name), "rb") as fh:
        actual = hashlib.sha256(fh.read()).hexdigest()
    print(f"{'OK  ' if actual == digest else 'BAD '} {name}")
    if actual != digest:
        bad.append(name)
present = sorted(f for f in os.listdir(root) if f != "SHA256SUMS")
unlisted = [f for f in present if f not in listed]
for f in unlisted:
    print(f"UNLISTED {f}")
print(f"entries {len(listed)}; mismatches {len(bad)}; unlisted {len(unlisted)}")
print("RESULT", "PASS" if not bad and not unlisted else "FAIL")
sys.exit(0 if not bad and not unlisted else 1)
