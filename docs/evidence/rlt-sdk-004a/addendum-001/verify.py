"""RLT-SDK-004A addendum 001: fail-closed checks used by reproduce-hardened.sh.

Standard library only. Run with `python -I verify.py SUBCOMMAND ...`. Every subcommand prints one line per
finding and exits 0 only when every check holds; any violation, malformed input or unexpected error exits 1
(usage errors exit 2). Nothing is written except where an option names an output file.

Subcommands
    ancestry ROOT                     registered commits are ancestors of HEAD; planning blobs match
    accepted-files ROOT               only audit paths changed since the accepted record; original audit and
                                      registration unchanged; clean working tree
    inventory ROOT SUMS --cover P... [--exclude P...] [--pin SHA256]
                                      digest inventory: well formed, unique, complete for the covered paths
    kernel DIR COMMIT SHA256 [--accept-host-build]
                                      RLT checkout identity, clean tracked files, executable digest
    installed PYTHON ROOT             the interpreter imports rlt_rv, rlt_sdk and rlt_studio built from ROOT
    suite LOG EXIT RAN                a unittest log: exit 0, exactly RAN tests, final status OK
    probes NEW RECORDED [--no-skips]  probe results: same ID set, unique IDs, same outcomes, no probe errors
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import stat
import subprocess
import sys
from pathlib import Path

ACCEPTED_RECORD = "e3d413b0bd4d4abbc72105933d422541c6f5386c"
STUDIO_CANDIDATE = "241163b5f8a4fb061cb9563ab1cac1ae757a6087"
CORRECTION_CANDIDATE = "2fb24b8c2b3150ac612f8886c04bb2c77f4a9919"
REGISTRATION_COMMIT = "d699da748088a0f058a14ae51e098e3468f5d955"
AUDIT_COMMIT = "dac176e581695af21cfd541409f75f42b53f8ebb"
PLANNING_COMMIT = "b26006df9042d522865cfb66520b86c1ea921316"
PLANNING_BLOBS = {"BACKLOG.md": "e18e128e963101d49186604bda6068f53a2a4c88", "ROADMAP.md": "75e43d8c61a7be8c66416fd5b6a1774e270d393d"}
REGISTRATION = "docs/RLT-SDK-004A-REGISTRATION.md"
ORIGINAL_AUDIT = ("docs/RLT-SDK-004A-AUDIT.md", "docs/RLT-SDK-004A-REMEDIATION-PLAN.md", "docs/RLT-SDK-004A-SEMANTIC-POLICY-PROPOSAL.md")
ORIGINAL_EVIDENCE_PREFIX = "docs/evidence/rlt-sdk-004a/"
ADDENDUM_PREFIX = "docs/evidence/rlt-sdk-004a/addendum-001/"
ADDENDUM_DOCS = ("docs/RLT-SDK-004A-ADDENDUM-001.md", "docs/RLT-SDK-004A-SEMANTIC-POLICY-AMENDMENT-001.md")
ALLOWED_CHANGES = (REGISTRATION, *ORIGINAL_AUDIT, *ADDENDUM_DOCS)

FAILURES: list[str] = []


def bad(msg: str) -> None:
    FAILURES.append(msg)
    print(f"FAIL  {msg}")


def ok(msg: str) -> None:
    print(f"ok    {msg}")


def git(root, *args, check=True) -> str:
    cp = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)
    if check and cp.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)}: {cp.stderr.strip()}")
    return cp.stdout.strip() if cp.returncode == 0 else ""


def is_ancestor(root, c) -> bool:
    return subprocess.run(["git", "-C", str(root), "merge-base", "--is-ancestor", c, "HEAD"], capture_output=True).returncode == 0


def sha_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# ----------------------------------------------------------------------------- ancestry

def cmd_ancestry(a) -> None:
    root = a.root
    for c in (ACCEPTED_RECORD, STUDIO_CANDIDATE, CORRECTION_CANDIDATE, REGISTRATION_COMMIT, AUDIT_COMMIT):
        (ok if is_ancestor(root, c) else bad)(f"{c[:12]} is an ancestor of HEAD")
    for (x, y) in ((CORRECTION_CANDIDATE, STUDIO_CANDIDATE), (STUDIO_CANDIDATE, ACCEPTED_RECORD), (ACCEPTED_RECORD, REGISTRATION_COMMIT)):
        anc = subprocess.run(["git", "-C", str(root), "merge-base", "--is-ancestor", x, y], capture_output=True).returncode == 0
        (ok if anc else bad)(f"{x[:12]} is an ancestor of {y[:12]}")
    if git(root, "cat-file", "-t", PLANNING_COMMIT, check=False) != "commit":
        subprocess.run(["git", "-C", str(root), "fetch", "-q", "--depth=1", "origin", PLANNING_COMMIT], capture_output=True)
    for path, blob in PLANNING_BLOBS.items():
        got = git(root, "rev-parse", f"{PLANNING_COMMIT}:{path}", check=False)
        (ok if got == blob else bad)(f"planning {path} blob {got or '(unavailable)'} == {blob[:12]}")


# ----------------------------------------------------------------------------- accepted files

def cmd_accepted_files(a) -> None:
    root = a.root
    changed = [p for p in git(root, "diff", "--name-only", ACCEPTED_RECORD, "HEAD").splitlines() if p]
    outside = [p for p in changed if p not in ALLOWED_CHANGES and not p.startswith(ORIGINAL_EVIDENCE_PREFIX)]
    (ok if not outside else bad)(f"changes since the accepted record limited to audit paths ({len(changed)} changed; outside: {outside})")
    reg = git(root, "diff", "--name-only", REGISTRATION_COMMIT, "HEAD", "--", REGISTRATION)
    (ok if not reg else bad)("registration unchanged since " + REGISTRATION_COMMIT[:12])
    orig = [p for p in git(root, "diff", "--name-only", AUDIT_COMMIT, "HEAD", "--", *ORIGINAL_AUDIT, ORIGINAL_EVIDENCE_PREFIX).splitlines()
            if p and not p.startswith(ADDENDUM_PREFIX)]
    (ok if not orig else bad)(f"original audit findings and evidence unchanged since {AUDIT_COMMIT[:12]} (changed: {orig})")
    status = git(root, "status", "--porcelain", "--untracked-files=all")
    (ok if not status else bad)(f"working tree clean (status: {status.splitlines()[:5]})")


# ----------------------------------------------------------------------------- inventory

LINE = re.compile(r"^([0-9a-f]{64})  (\S(?:.*\S)?)$")


def _safe(rel: str) -> bool:
    return bool(rel) and not rel.startswith("/") and "\\" not in rel and ".." not in rel.split("/") and "\x00" not in rel


def cmd_inventory(a) -> None:
    root = Path(a.root).resolve()
    sums = root / a.sums
    if a.pin:
        got = sha_file(sums)
        (ok if got == a.pin else bad)(f"{a.sums} digest {got[:16]}… == pinned {a.pin[:16]}…")
    entries: dict[str, str] = {}
    for n, line in enumerate(sums.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip() or line.startswith("#"):
            continue
        m = LINE.match(line)
        if not m:
            bad(f"{a.sums}:{n}: malformed line {line[:80]!r}")
            continue
        d, rel = m.groups()
        if not _safe(rel):
            bad(f"{a.sums}:{n}: unsafe path {rel!r}")
            continue
        if rel in entries:
            bad(f"{a.sums}:{n}: duplicate entry {rel}")
            continue
        entries[rel] = d
    cover = [c.rstrip("/") for c in a.cover]
    exclude = [e.rstrip("/") for e in (a.exclude or [])] + [a.sums]

    def covered(rel: str) -> bool:
        if any(rel == e or rel.startswith(e + "/") for e in exclude):
            return False
        return any(rel == c or rel.startswith(c + "/") for c in cover)

    present: set[str] = set()
    for c in cover:
        p = root / c
        if p.is_file() or p.is_symlink():
            present.add(c)
        elif p.is_dir():
            for dp, dns, fns in os.walk(p, followlinks=False):
                dns[:] = [d for d in dns if d != "__pycache__"]
                for fn in fns:
                    rel = Path(dp, fn).relative_to(root).as_posix()
                    present.add(rel)
    present = {r for r in present if covered(r)}
    listed = {r for r in entries}
    for r in sorted(listed - present):
        bad(f"listed but absent or out of scope: {r}")
    for r in sorted(present - listed):
        bad(f"present but unlisted: {r}")
    checked = 0
    for r in sorted(listed & present):
        p = root / r
        st = os.lstat(p)
        if not stat.S_ISREG(st.st_mode):
            bad(f"{r}: not a regular file")
            continue
        if sha_file(p) != entries[r]:
            bad(f"{r}: digest differs from the inventory")
            continue
        checked += 1
    (ok if checked == len(listed) and listed else bad)(f"{checked} of {len(listed)} inventory entries verified; {len(present)} covered files")


# ----------------------------------------------------------------------------- kernel

def cmd_kernel(a) -> None:
    d = Path(a.dir)
    if not (d / ".git").exists():
        bad(f"{d}: not a git checkout")
        return
    head = git(d, "rev-parse", "HEAD", check=False)
    (ok if head == a.commit else bad)(f"{d.name}: HEAD {head or '(none)'} == pinned {a.commit[:12]}")
    dirty = git(d, "status", "--porcelain", "--untracked-files=no", check=False)
    (ok if dirty == "" else bad)(f"{d.name}: tracked files clean ({dirty.splitlines()[:3]})")
    exe = d / "target" / "release" / "rlt"
    if not exe.is_file() or exe.is_symlink() or not os.access(exe, os.X_OK):
        bad(f"{d.name}: {exe} is not an executable regular file")
        return
    got = sha_file(exe)
    if got == a.sha256:
        ok(f"{d.name}: executable sha256 {got[:16]}… == recorded")
    elif a.accept_host_build:
        print(f"NOTE  {d.name}: executable sha256 {got} differs from recorded {a.sha256}; accepted as a host build difference by operator option")
    else:
        bad(f"{d.name}: executable sha256 {got} differs from recorded {a.sha256} (rebuild here, or pass the host-build option explicitly)")


# ----------------------------------------------------------------------------- installed packages

PKGS = {"rlt_rv": "src/rlt_rv", "rlt_sdk": "sdk/src/rlt_sdk", "rlt_studio": "studio/src/rlt_studio"}


def cmd_installed(a) -> None:
    code = "import json, rlt_rv, rlt_sdk, rlt_studio, os; print(json.dumps({m.__name__: os.path.dirname(m.__file__) for m in (rlt_rv, rlt_sdk, rlt_studio)}))"
    cp = subprocess.run([a.python, "-I", "-c", code], capture_output=True, text=True, cwd="/")
    if cp.returncode != 0:
        bad(f"{a.python} cannot import the packages: {cp.stderr.strip()[-300:]}")
        return
    try:
        dirs = json.loads(cp.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        bad(f"{a.python}: unreadable package locations")
        return
    root = Path(a.root)
    for mod, src in PKGS.items():
        inst, ref = Path(dirs[mod]), root / src
        if inst.resolve() == ref.resolve():
            bad(f"{mod}: imported from the checkout itself, not an installation")
            continue
        def files(base):
            return {p.relative_to(base).as_posix(): sha_file(p) for p in base.rglob("*")
                    if p.is_file() and "__pycache__" not in p.parts and not p.name.endswith((".pyc", ".pyo"))}
        fi, fr = files(inst), files(ref)
        py_i, py_r = {k for k in fi if k.endswith(".py")}, {k for k in fr if k.endswith(".py")}
        diff = sorted(k for k in fr if k in fi and fi[k] != fr[k])
        missing = sorted(py_r - py_i)
        extra = sorted(py_i - py_r)
        (ok if not (diff or missing or extra) else bad)(
            f"{mod}: installed files match the checkout (differ {diff[:3]}, missing {missing[:3]}, extra {extra[:3]})")


# ----------------------------------------------------------------------------- suite logs

def cmd_suite(a) -> None:
    text = Path(a.log).read_text(encoding="utf-8", errors="replace")
    (ok if a.exit == 0 else bad)(f"{a.log}: exit status {a.exit} == 0")
    ran = re.findall(r"^Ran (\d+) tests? in ", text, re.M)
    (ok if ran == [str(a.ran)] else bad)(f"{a.log}: ran {ran} == exactly one 'Ran {a.ran}'")
    status = [l for l in text.splitlines() if re.match(r"^(OK|FAILED)\b", l)]
    (ok if len(status) == 1 and status[0].startswith("OK") else bad)(f"{a.log}: final status {status}")
    errs = re.findall(r"^(FAIL|ERROR): ", text, re.M)
    (ok if not errs else bad)(f"{a.log}: {len(errs)} FAIL/ERROR entries")


# ----------------------------------------------------------------------------- probes

OUTCOMES = ("HANDLED", "DEFECT_REPRODUCED", "BOUNDARY", "SKIPPED", "PROBE_ERROR")


def _load_probes(path: str, label: str):
    try:
        doc = json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=_no_dupes)
    except (OSError, ValueError) as exc:
        bad(f"{label}: unreadable ({exc})")
        return None
    if not isinstance(doc, dict) or doc.get("format") != "rlt-sdk-004a/probe-results/1" or not isinstance(doc.get("probes"), list):
        bad(f"{label}: not an rlt-sdk-004a/probe-results/1 document")
        return None
    ids = [p.get("id") for p in doc["probes"] if isinstance(p, dict)]
    if len(ids) != len(doc["probes"]):
        bad(f"{label}: a probe record is not an object")
    dup = sorted({i for i in ids if ids.count(i) > 1})
    (ok if not dup else bad)(f"{label}: probe IDs unique (duplicates {dup})")
    unknown = sorted({p.get("outcome") for p in doc["probes"] if isinstance(p, dict)} - set(OUTCOMES))
    (ok if not unknown else bad)(f"{label}: outcomes in the vocabulary (unknown {unknown})")
    counts = {k: sum(p.get("outcome") == k for p in doc["probes"]) for k in OUTCOMES}
    summ = doc.get("summary", {})
    (ok if all(summ.get(k, 0) == counts[k] for k in OUTCOMES) else bad)(f"{label}: summary {summ} agrees with the records {counts}")
    return doc


def _no_dupes(pairs):
    d = {}
    for k, v in pairs:
        if k in d:
            raise ValueError(f"duplicate key {k!r}")
        d[k] = v
    return d


def cmd_probes(a) -> None:
    new, rec = _load_probes(a.new, "new run"), _load_probes(a.recorded, "recorded run")
    if new is None or rec is None:
        return
    n = {p["id"]: p for p in new["probes"]}
    r = {p["id"]: p for p in rec["probes"]}
    (ok if set(n) == set(r) and len(n) == len(new["probes"]) else bad)(
        f"probe ID sets equal ({len(n)} vs {len(r)}; missing {sorted(set(r) - set(n))}, extra {sorted(set(n) - set(r))})")
    errs = sorted(i for i, p in n.items() if p["outcome"] == "PROBE_ERROR")
    (ok if not errs else bad)(f"no probe errors ({errs})")
    if a.no_skips:
        sk = sorted(i for i, p in n.items() if p["outcome"] == "SKIPPED")
        (ok if not sk else bad)(f"no skipped probes ({sk})")
    mism = sorted((i, r[i]["outcome"], n[i]["outcome"]) for i in set(n) & set(r) if n[i]["outcome"] != r[i]["outcome"])
    (ok if not mism else bad)(f"outcomes identical to the recorded run (mismatches {mism})")
    req = sorted(i for i in set(n) & set(r) if n[i].get("requirement") != r[i].get("requirement"))
    (ok if not req else bad)(f"requirement assignments identical ({req})")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="verify.py")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("ancestry"); s.add_argument("root")
    s = sub.add_parser("accepted-files"); s.add_argument("root")
    s = sub.add_parser("inventory"); s.add_argument("root"); s.add_argument("sums")
    s.add_argument("--cover", nargs="+", required=True); s.add_argument("--exclude", nargs="*"); s.add_argument("--pin")
    s = sub.add_parser("kernel"); s.add_argument("dir"); s.add_argument("commit"); s.add_argument("sha256")
    s.add_argument("--accept-host-build", action="store_true")
    s = sub.add_parser("installed"); s.add_argument("python"); s.add_argument("root")
    s = sub.add_parser("suite"); s.add_argument("log"); s.add_argument("exit", type=int); s.add_argument("ran", type=int)
    s = sub.add_parser("probes"); s.add_argument("new"); s.add_argument("recorded"); s.add_argument("--no-skips", action="store_true")
    a = ap.parse_args(argv)
    try:
        {"ancestry": cmd_ancestry, "accepted-files": cmd_accepted_files, "inventory": cmd_inventory, "kernel": cmd_kernel,
         "installed": cmd_installed, "suite": cmd_suite, "probes": cmd_probes}[a.cmd](a)
    except Exception as exc:  # any unexpected condition is a failure, never a pass
        bad(f"{a.cmd}: {type(exc).__name__}: {exc}")
    print(f"{a.cmd}: {'FAILED' if FAILURES else 'PASSED'} ({len(FAILURES)} failure(s))")
    return 1 if FAILURES else 0


if __name__ == "__main__":
    sys.exit(main())
