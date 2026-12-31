#!/usr/bin/env python3
"""Candidate 4 input checks. Python 3.10 standard library, git, dpkg-deb and gpgv. Runs none of the
content it checks.

  crates LOCK CARGO_HOME       every cached .crate named in LOCK has the locked SHA-256, and every
                               locked git commit is present with all its objects hashing correctly.
                               Locked but uncached crates are listed: an offline build that needs
                               one stops by itself
  unpacked LOCK CARGO_HOME     unpacked sources equal the checked .crate files and git commits
  provenance PINS DIR          Ubuntu's signature covers the index digests, the indexes cover the
                               pinned packages, and the package files match
  packages PINS DIR EXTRACTED  EXTRACTED holds exactly the files of the pinned packages
  sysroot ARCHIVE SHA DIR      DIR holds exactly the files of the pinned archive
  tree DIR                     print one digest over all file names, types, modes and contents
"""
import hashlib
import os
import re
import subprocess
import sys
import tarfile
from pathlib import Path

KEYRING = "/usr/share/keyrings/ubuntu-archive-keyring.gpg"
INDEXES = {"main": "Packages-main.gz", "universe": "Packages-universe.gz"}


def sha(stream):
    h = hashlib.sha256()
    for block in iter(lambda: stream.read(1 << 20), b""):
        h.update(block)
    return h.hexdigest()


def sha_file(p):
    with open(p, "rb") as f:
        return sha(f)


def files(root):
    return {str(p.relative_to(root)) for p in root.rglob("*") if p.is_symlink() or not p.is_dir()}


def finish(summary, bad):
    print(f"{summary} failed={len(bad)}")
    for b in bad[:20]:
        print("  FAILED", b)
    return not bad


def parse_lock(text):
    """[[package]] tables only. Any other header ends the current table, so later tables such as
    [[patch.unused]] cannot overwrite the fields of the last package."""
    out, cur = [], None
    for line in text.splitlines():
        if re.match(r"\[", line):
            cur = {} if line == "[[package]]" else None
            if cur is not None:
                out.append(cur)
            continue
        m = re.fullmatch(r'(name|version|source|checksum) = "([^"\\]*)"', line)
        if m and cur is not None:
            if m[1] in cur:
                raise ValueError(f"duplicate {m[1]} in {cur}")
            cur[m[1]] = m[2]
    for p in out:
        src = p.get("source", "")
        good = "name" in p and "version" in p and (
            "source" not in p
            or src.startswith("registry+") and re.fullmatch("[0-9a-f]{64}", p.get("checksum", ""))
            or src.startswith("git+") and re.fullmatch("[0-9a-f]{40}", src.rpartition("#")[2]))
        if not good:
            raise ValueError(f"unsupported package entry {p}")
    try:
        import tomllib  # Python 3.11+: compare with a real TOML parser when there is one
    except ImportError:
        return out
    keys = ("name", "version", "source", "checksum")
    if out != [{k: p[k] for k in keys if k in p} for p in tomllib.loads(text)["package"]]:
        raise ValueError("lock parser disagrees with tomllib")
    return out


def split_lock(lock):
    pk = parse_lock(Path(lock).read_text())
    reg = {f"{p['name']}-{p['version']}": p["checksum"] for p in pk if p.get("source", "").startswith("registry+")}
    git = [p for p in pk if p.get("source", "").startswith("git+")]
    return pk, reg, git


def git_out(repo, *args):
    env = {"PATH": "/usr/bin:/bin", "HOME": "/nonexistent", "GIT_CONFIG_NOSYSTEM": "1", "GIT_NO_REPLACE_OBJECTS": "1",
           "GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "safe.directory", "GIT_CONFIG_VALUE_0": "*"}
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, env=env)
    return r.returncode, r.stdout


def crates(lock, home):
    pk, reg, git = split_lock(lock)
    bad, absent = [], []
    cache = {}
    for p in Path(home).glob("registry/cache/*/*.crate"):
        cache.setdefault(p.name[:-6], []).append(p)
    for label, want in reg.items():
        if label not in cache:
            absent.append(label)
        bad += [str(p) for p in cache.get(label, []) if sha_file(p) != want]
    commits, dbs = {p["source"].rpartition("#")[2] for p in git}, list(Path(home).glob("git/db/*"))
    for d in dbs:
        here = sorted(c for c in commits if git_out(d, "cat-file", "-e", c + "^{commit}")[0] == 0)
        commits -= set(here)
        if here and git_out(d, "fsck", "--full", "--no-dangling", *here)[0] != 0:
            bad.append(f"git objects in {d.name}")
    bad += [f"missing git commit {c}" for c in sorted(commits)]
    for a in absent:
        print("  ABSENT", a)
    return finish(f"packages={len(pk)} registry={len(reg)} git={len(git)} path={len(pk) - len(reg) - len(git)} "
                  f"absent={len(absent)}", bad) and len(reg) > len(absent)


def unpacked(lock, home):
    _, reg, git = split_lock(lock)
    bad, n = [], 0
    for src in sorted(Path(home).glob("registry/src/*/*")):
        if src.name not in reg:
            continue  # belongs to the other lockfile, which is checked separately
        crate = Path(home) / "registry/cache" / src.parent.name / (src.name + ".crate")
        if not crate.is_file() or sha_file(crate) != reg[src.name]:
            bad.append(f"no checked crate for {src.name}")
            continue
        n += 1
        seen = {".cargo-ok"}
        with tarfile.open(crate) as t:
            for m in t:
                if m.isdir():
                    continue
                rel = m.name.partition("/")[2]
                seen.add(rel)
                f = t.extractfile(m) if m.isfile() else None
                p = src / rel
                if f is None or p.is_symlink() or not p.is_file() or sha(f) != sha_file(p):
                    bad.append(f"{src.name}/{rel}")
        bad += [f"extra {src.name}/{x}" for x in sorted(files(src) - seen)]
    commits, g = {p["source"].rpartition("#")[2] for p in git}, 0
    for co in sorted(Path(home).glob("git/checkouts/*/*")):
        head = git_out(co, "rev-parse", "HEAD")[1].decode().strip()
        if head not in commits:
            continue
        g += 1
        seen = {".cargo-ok"}
        for e in git_out(co, "ls-tree", "-r", "-z", head)[1].split(b"\0")[:-1]:
            meta, name = e.split(b"\t", 1)
            mode, _, blob = meta.decode().split()
            name = os.fsdecode(name)
            seen.add(name)
            p = co / name
            if mode == "160000":
                bad.append(f"submodule not supported {co.name}/{name}")
                continue
            if mode == "120000":
                data = os.fsencode(os.readlink(p)) if p.is_symlink() else None
            else:
                data = p.read_bytes() if p.is_file() and not p.is_symlink() else None
            if data is None or hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest() != blob:
                bad.append(f"{co.name}/{name}")
        have = {x for x in files(co) if x != ".git" and not x.startswith(".git/")}
        bad += [f"extra {co.name}/{x}" for x in sorted(have - seen)]
    return finish(f"unpacked_crates={n} git_checkouts={g}", bad) and n > 0


def pins(path):
    return [line.split() for line in Path(path).read_text().splitlines()]


def packages_match(pin_file, d):
    return [p for s, size, p in pins(pin_file)
            if not (f := Path(d) / Path(p).name).is_file() or f.stat().st_size != int(size) or sha_file(f) != s]


def provenance(pin_file, d):
    import gzip
    d = Path(d)
    # Use only the text gpgv verified, never the surrounding file.
    r = subprocess.run(["gpgv", "--keyring", KEYRING, "--output", "-", str(d / "InRelease")], capture_output=True)
    if r.returncode != 0:
        return finish("signature=BAD", ["InRelease"])
    signed = r.stdout.decode()
    listed = {m[3]: m[1] for m in re.finditer(r"^ ([0-9a-f]{64}) +(\d+) (\S+)$", signed, re.M)}
    bad, stanzas = [], []
    for comp, name in INDEXES.items():
        if listed.get(f"{comp}/binary-amd64/Packages.gz") != sha_file(d / name):
            bad.append(name)
        else:
            stanzas += gzip.decompress((d / name).read_bytes()).decode().split("\n\n")
    known = {tuple(re.search(rf"^{k}: (.*)$", s, re.M)[1] for k in ("SHA256", "Size", "Filename"))
             for s in stanzas if s.strip()}
    bad += ["not in signed index " + p[2] for p in pins(pin_file) if tuple(p) not in known]
    bad += packages_match(pin_file, d)
    date = re.search(r"^Date: (.*)$", signed, re.M)[1]
    return finish(f"signature=GOOD suite={re.search(r'^Suite: (.*)$', signed, re.M)[1]} date='{date}' "
                  f"packages={len(pins(pin_file))}", bad)


def packages(pin_file, d, root):
    root, bad, seen = Path(root).resolve(), packages_match(pin_file, d), set()
    for _, _, path in pins(pin_file) if not bad else []:
        with subprocess.Popen(["dpkg-deb", "--fsys-tarfile", str(Path(d) / Path(path).name)],
                              stdout=subprocess.PIPE) as proc:
            compare(proc.stdout, "r|", root, seen, bad)
        if proc.returncode != 0:
            bad.append("unreadable " + path)
    bad += ["extra " + x for x in sorted(files(root) - seen)]
    return finish(f"package_files={len(seen)}", bad) and bool(seen)


def compare(stream, mode, root, seen, bad):
    digests = {}
    with tarfile.open(fileobj=stream, mode=mode) as t:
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
                if m.isfile():
                    digests[name] = sha(t.extractfile(m))
                want = digests.get(os.path.normpath(m.linkname) if m.islnk() else name)
                ok = want is not None and p.is_file() and not p.is_symlink() and sha_file(p) == want
            if not ok:
                bad.append(name)


def sysroot(archive, want, root):
    if sha_file(archive) != want:
        return finish("archive digest", [archive])
    root, seen, bad = Path(root).resolve(), set(), []
    with open(archive, "rb") as f:
        compare(f, "r:*", root, seen, bad)
    have = files(root)
    bad += ["extra " + x for x in sorted(have - seen)]
    return finish(f"archive_files={len(seen)} installed_files={len(have)}", bad) and bool(seen)


def tree(root):
    h, root = hashlib.sha256(), Path(root).resolve()
    names = sorted(files(root))
    for name in names:
        p = root / name
        kind, val = ("L", os.readlink(p)) if p.is_symlink() else (f"F{p.stat().st_mode & 0o111:o}", sha_file(p))
        h.update(f"{kind}\0{name}\0{val}\n".encode())
    print(f"{h.hexdigest()} files={len(names)}")
    return bool(names)


if __name__ == "__main__":
    table = {"crates": (crates, 2), "unpacked": (unpacked, 2), "provenance": (provenance, 2),
             "packages": (packages, 3), "sysroot": (sysroot, 3), "tree": (tree, 1)}
    if len(sys.argv) < 2 or sys.argv[1] not in table or len(sys.argv) != table[sys.argv[1]][1] + 2:
        raise SystemExit(__doc__)
    raise SystemExit(0 if table[sys.argv[1]][0](*sys.argv[2:]) else 1)
