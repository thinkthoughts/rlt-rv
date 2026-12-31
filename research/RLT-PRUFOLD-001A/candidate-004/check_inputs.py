#!/usr/bin/env python3
"""Candidate 4 input checks. Python 3.10 standard library only; runs nothing it reads.

  crates LOCK CARGO_HOME      every cached .crate named in LOCK has the locked SHA-256. Entries that
                              are locked but not cached are listed: an offline build that needs one
                              stops by itself. Every locked git commit must be present
  sysroot ARCHIVE SHA DIR     DIR holds exactly the regular files of the pinned archive
  tree DIR                    print one digest over all file names, types and contents in DIR
"""
import hashlib
import os
import re
import subprocess
import sys
import tarfile
from pathlib import Path


def sha(stream):
    h = hashlib.sha256()
    for block in iter(lambda: stream.read(1 << 20), b""):
        h.update(block)
    return h.hexdigest()


def sha_file(p):
    with open(p, "rb") as f:
        return sha(f)


def crates(lock, home):
    reg = git = 0
    bad, absent = [], []
    cache = {p.name: p for p in Path(home).glob("registry/cache/*/*.crate")}
    dbs = list(Path(home).glob("git/db/*"))
    for block in Path(lock).read_text().split("[[package]]")[1:]:
        f = dict(re.findall(r'^(name|version|source|checksum) = "(.*)"$', block, re.M))
        src = f.get("source", "")
        label = f"{f['name']}-{f['version']}"
        if src.startswith("registry+"):
            reg += 1
            p = cache.get(label + ".crate")
            if p is None:
                absent.append(label)
            elif "checksum" not in f or sha_file(p) != f["checksum"]:
                bad.append(label)
        elif src.startswith("git+"):
            git += 1
            commit = src.rsplit("#", 1)[1]
            if not any(subprocess.run(["git", "--git-dir", str(d), "cat-file", "-e", commit + "^{commit}"],
                                      capture_output=True).returncode == 0 for d in dbs):
                bad.append(label)
    print(f"registry={reg} git={git} absent={len(absent)} failed={len(bad)}")
    for b in absent:
        print("  ABSENT", b)
    for b in bad[:20]:
        print("  FAILED", b)
    return not bad and reg > len(absent)


def sysroot(archive, want, root):
    if sha_file(archive) != want:
        print("archive digest mismatch")
        return False
    root, seen, bad = Path(root).resolve(), set(), []
    with tarfile.open(archive) as t:
        for m in t:
            if m.isdir():
                continue
            name = os.path.normpath(m.name)
            if name.startswith(("..", "/")):
                bad.append("escape " + name)
                continue
            seen.add(name)
            p = root / name
            if m.issym():
                ok = p.is_symlink() and os.readlink(p) == m.linkname
            else:
                src = t.extractfile(m)
                ok = src is not None and p.is_file() and sha(src) == sha_file(p)
            if not ok:
                bad.append(name)
    have = {str(p.relative_to(root)) for p in root.rglob("*") if p.is_symlink() or p.is_file()}
    bad += ["extra " + x for x in sorted(have - seen)]
    print(f"archive_files={len(seen)} installed_files={len(have)} failed={len(bad)}")
    for b in bad[:20]:
        print("  FAILED", b)
    return not bad and bool(seen)


def tree(root):
    h, n = hashlib.sha256(), 0
    root = Path(root).resolve()
    for p in sorted(x for x in root.rglob("*") if x.is_symlink() or x.is_file()):
        kind, val = ("L", os.readlink(p)) if p.is_symlink() else ("F", sha_file(p))
        h.update(f"{kind}\0{p.relative_to(root)}\0{val}\n".encode())
        n += 1
    print(f"{h.hexdigest()} files={n}")
    return n > 0


if __name__ == "__main__":
    fn, argc = {"crates": (crates, 2), "sysroot": (sysroot, 3), "tree": (tree, 1)}[sys.argv[1]]
    if len(sys.argv) != argc + 2:
        raise SystemExit(__doc__)
    raise SystemExit(0 if fn(*sys.argv[2:]) else 1)
