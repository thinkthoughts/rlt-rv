"""RLT-SDK-004B fail-closed record checks used by scripts/sdk004b-acceptance.sh (correction 001).

Correction 001 (docs/RLT-SDK-004B-CORRECTION-001.md): every producer's exit status is validated (--producer-exit);
every stage writes a record bound to its stage ID (--stage); the summarizer accepts only well-formed stage tables and
established records; identity evidence (B8-IDENTITIES) and the sealed manifest (seal, finalize) are mandatory.

    python -I check.py SUBCOMMAND ... --record OUT.json

Every subcommand writes a JSON record {check, status, findings, ...} and exits 0 only when its status is the
passing one; any violation, malformed input or unexpected error exits 1 (usage 2). The procedure derives each
stage's status from these records and the overall status from the stage records, never from printed labels.
"""

from __future__ import annotations

import argparse
import fnmatch
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

BASE = "4705bbb67bbe92341be993a9a07c7737b48a4874"
REGISTRATION_COMMIT = "c3034f0aee2d4fd2fa506dfbd8fed335ee3a81f8"
SUPPLEMENT_COMMIT = "6977ece1d7bcce6aa2ceed1f3ced6611eaaf8749"
ANCESTORS = (BASE, REGISTRATION_COMMIT, SUPPLEMENT_COMMIT, "dac176e581695af21cfd541409f75f42b53f8ebb",
             "e3d413b0bd4d4abbc72105933d422541c6f5386c", "241163b5f8a4fb061cb9563ab1cac1ae757a6087", "2fb24b8c2b3150ac612f8886c04bb2c77f4a9919")
OUTCOME_SPEC_SHA256 = "dc77329df900cfbcdd7ae556afd5290df44db9af3913b699e7d40da5cc05ec0c"
RV004_DIGEST = "7afbdb9fbcc2463b354b20d96df6b868f9fd4cd6b4b4c7241e8b38bd5e306b63"
REGISTERED_PROBE_CHANGES = {"P-001": "HANDLED", "P-003": "HANDLED", "P-004": "HANDLED", "P-015": "HANDLED", "P-019": "HANDLED"}
UNCHANGED_TREES = ("formal", "spec", "examples", "docs/DECISION_TABLE.md", "src/rlt_rv/semantics.py", "sdk/src/rlt_sdk/workspace",
                   "studio/src/rlt_studio/static", ".github", "sdk/scripts", "backends", "src/rlt_rv/data", "sdk/src/rlt_sdk/demos")

F: list[str] = []
REC: dict = {}


def bad(msg):
    F.append(msg)
    print(f"FAIL  {msg}")


def ok(msg):
    print(f"ok    {msg}")


def expect(cond, msg):
    (ok if cond else bad)(msg)
    return cond


def git(root, *a, check=True):
    cp = subprocess.run(["git", "-C", str(root), *a], capture_output=True, text=True)
    if check and cp.returncode:
        raise RuntimeError(f"git {' '.join(a)}: {cp.stderr.strip()}")
    return cp.stdout.strip()


def sha_file(p) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def strict(path):
    def hook(pairs):
        d = {}
        for k, v in pairs:
            if k in d:
                raise ValueError(f"duplicate key {k!r}")
            d[k] = v
        return d
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=hook)


# ----------------------------------------------------------------------------- identity and files

def c_identity(a):
    root = a.root
    REC["head"] = git(root, "rev-parse", "HEAD")
    REC["tree"] = git(root, "rev-parse", "HEAD^{tree}")
    for c in ANCESTORS:
        expect(subprocess.run(["git", "-C", root, "merge-base", "--is-ancestor", c, "HEAD"], capture_output=True).returncode == 0,
               f"{c[:12]} is an ancestor of HEAD")
    expect(not git(root, "diff", "--name-only", REGISTRATION_COMMIT, "HEAD", "--", "docs/RLT-SDK-004B-REGISTRATION.md"),
           "registration unchanged since its commit")
    expect(_only_appended(root, "docs/RLT-SDK-004B-CONTROLS.md"), "registration supplement unchanged except for appended amendments")
    old = json.loads(git(root, "show", f"{SUPPLEMENT_COMMIT}:docs/evidence/rlt-sdk-004b/controls-roster.json"))
    new = strict(Path(root, "docs/evidence/rlt-sdk-004b/controls-roster.json"))
    added = {x for am in new.get("amendments", []) for x in am.get("added_controls", [])}
    oc, nc = {c["id"]: c for c in old["controls"]}, {c["id"]: c for c in new["controls"]}
    expect(all(nc.get(i) == c for i, c in oc.items()), "every originally registered control and expectation unchanged")
    expect(set(nc) - set(oc) == added, f"controls added only by recorded amendments ({sorted(set(nc) - set(oc))} vs {sorted(added)})")
    REC["roster"] = {"controls": len(nc), "original": len(oc), "amendments": [am["id"] for am in new.get("amendments", [])]}
    status = git(root, "status", "--porcelain", "--untracked-files=all")
    expect(not status, f"working tree clean ({status.splitlines()[:5]})")
    REC["status"] = "PASS" if not F else "FAIL"


def _only_appended(root, path):
    old = git(root, "show", f"{SUPPLEMENT_COMMIT}:{path}")
    new = Path(root, path).read_text()
    return new.startswith(old)


def c_changed_files(a):
    roster = strict(a.roster)
    exact, globs = set(), []
    for key, files in roster["registered_changes"].items():
        if key == "unchanged_by_registration":
            continue
        for f in files:
            p = f.split(" (")[0].strip()
            if "*" in p:
                globs.append(p.replace("/**", "/*"))
            else:
                exact.add(p)
    changed = [p for p in git(a.root, "diff", "--name-only", BASE, "HEAD").splitlines() if p]
    REC["changed"] = changed
    unreg = [p for p in changed if p not in exact and not any(fnmatch.fnmatch(p, g) for g in globs)]
    expect(not unreg, f"every changed file is registered ({len(changed)} changed; unregistered {unreg})")
    unchanged_reg = sorted(p for p in exact if p not in changed)
    expect(not unchanged_reg, f"every registered file changed ({unchanged_reg})")
    REC["status"] = "MATCHES_REGISTERED" if not F else "DIFFERS"


def c_unchanged(a):
    root = a.root
    d = git(root, "diff", "--name-only", BASE, "HEAD", "--", *UNCHANGED_TREES)
    expect(not d, f"registered-unchanged trees untouched ({d.splitlines()[:5]})")
    docs = [p for p in git(root, "diff", "--name-only", "--diff-filter=MDR", BASE, "HEAD", "--", "docs").splitlines() if p
            and not p.startswith(("docs/RLT-SDK-004B-", "docs/evidence/rlt-sdk-004b/"))]
    expect(not docs, f"no earlier document or evidence modified or removed ({docs[:5]})")
    scripts = [p for p in git(root, "diff", "--name-only", "--diff-filter=MDR", BASE, "HEAD", "--", "scripts").splitlines() if p]
    expect(not scripts, f"no existing script modified ({scripts})")
    studio = [p for p in git(root, "diff", "--name-only", BASE, "HEAD", "--", "studio/src").splitlines() if p and p != "studio/src/rlt_studio/__init__.py"]
    expect(not studio, f"Studio source unchanged except its version ({studio})")
    vd = git(root, "diff", BASE, "HEAD", "--", "studio/src/rlt_studio/__init__.py")
    expect(all(not l.startswith(("+", "-")) or l.startswith(("+++", "---")) or "__version__" in l for l in vd.splitlines()),
           "studio/__init__.py: only __version__ changed")
    expect(sha_file(Path(root, "spec/history/verification-outcomes-1.0.0.json")) == OUTCOME_SPEC_SHA256, "verification-outcomes 1.0.0 digest")
    expect(sha_file(Path(root, "src/rlt_rv/data/verification-outcomes-1.0.0.json")) == OUTCOME_SPEC_SHA256, "packaged outcome spec digest")
    exp = strict(Path(root, "examples/rv004-synthetic/expected/assessment.json"))
    expect(exp.get("assessment_sha256") == RV004_DIGEST, "RV004 expected assessment digest")
    REC["status"] = "UNCHANGED" if not F else "CHANGED"


# ----------------------------------------------------------------------------- kernels and installation

def c_kernel(a):
    d = Path(a.dir)
    REC["name"] = d.name
    if not expect((d / ".git").exists(), f"{d}: git checkout"):
        REC["status"] = "FAIL"
        return
    head = git(d, "rev-parse", "HEAD", check=False)
    expect(head == a.commit, f"HEAD {head} == pinned {a.commit}")
    dirty = git(d, "status", "--porcelain", "--untracked-files=no", check=False)
    expect(not dirty, f"tracked files clean ({dirty.splitlines()[:3]})")
    exe = d / "target" / "release" / "rlt"
    if not expect(exe.is_file() and not exe.is_symlink() and os.access(exe, os.X_OK), "executable present"):
        REC["status"] = "FAIL"
        return
    observed = sha_file(exe)
    REC.update(commit=head, observed_executable_sha256=observed, cargo_lock_sha256=sha_file(d / "Cargo.lock") if (d / "Cargo.lock").is_file() else None,
               toolchain_file=(d / "rust-toolchain.toml").read_text().strip() if (d / "rust-toolchain.toml").is_file() else None,
               rustc=subprocess.run(["rustc", "--version"], capture_output=True, text=True, cwd=d).stdout.strip())
    if a.expect:
        REC["expected_executable_sha256"] = a.expect
        REC["executable_identity"] = "MATCHES_INDEPENDENT_EXPECTATION" if observed == a.expect else "DIFFERS_FROM_INDEPENDENT_EXPECTATION"
        expect(observed == a.expect, f"executable {observed} == independently supplied {a.expect}")
    else:
        REC["executable_identity"] = "HOST_BUILD_OBSERVED (no independent expectation; cross-machine binary identity not established)"
        ok(f"executable digest observed {observed} (host build; not compared)")
    REC["status"] = "PASS" if not F else "FAIL"


PKGS = {"rlt_rv": "src/rlt_rv", "rlt_sdk": "sdk/src/rlt_sdk", "rlt_studio": "studio/src/rlt_studio"}


def c_installed(a):
    code = ("import json, os, rlt_rv, rlt_sdk, rlt_studio; from importlib.metadata import version as v; "
            "print(json.dumps({'dirs': {m.__name__: os.path.dirname(m.__file__) for m in (rlt_rv, rlt_sdk, rlt_studio)}, "
            "'dist': {d: v(d) for d in ('rlt-rv', 'rlt-sdk', 'rlt-studio')}}))")
    producers_ok(a)  # interpreter creation, installation (and pip check where run)
    cp = subprocess.run([a.python, "-I", "-c", code], capture_output=True, text=True, cwd="/")
    if not expect(cp.returncode == 0, f"{a.python} imports the three packages ({cp.stderr.strip()[-200:]})"):
        REC["status"] = "FAIL"
        return
    info = json.loads(cp.stdout.strip().splitlines()[-1])
    REC["distributions"] = info["dist"]
    if a.expect_dist:
        want = dict(zip(("rlt-rv", "rlt-sdk", "rlt-studio"), a.expect_dist))
        expect(info["dist"] == want, f"distribution versions {info['dist']} == {want}")
    for mod, src in PKGS.items():
        inst, ref = Path(info["dirs"][mod]), Path(a.root) / src
        expect(inst.resolve() != ref.resolve(), f"{mod} imported from an installation, not the checkout")

        def files(b):
            return {p.relative_to(b).as_posix(): sha_file(p) for p in b.rglob("*") if p.is_file() and "__pycache__" not in p.parts
                    and not p.name.endswith((".pyc", ".pyo"))}
        fi, fr = files(inst), files(ref)
        diff = sorted(k for k in fr if k in fi and fi[k] != fr[k])
        miss = sorted(k for k in fr if k.endswith(".py") and k not in fi)
        extra = sorted(k for k in fi if k.endswith(".py") and k not in fr)
        expect(not (diff or miss or extra), f"{mod}: installed files equal the checkout (differ {diff[:3]}, missing {miss[:3]}, extra {extra[:3]})")
    REC["status"] = "PASS" if not F else "FAIL"


# ----------------------------------------------------------------------------- suites

def c_suite(a):
    text = Path(a.log).read_text(encoding="utf-8", errors="replace")
    expect(a.exit == 0, f"exit {a.exit} == 0")
    ran = re.findall(r"^Ran (\d+) tests? in ", text, re.M)
    expect(ran == [str(a.ran)], f"ran {ran} == exactly one 'Ran {a.ran}'")
    final = [l for l in text.splitlines() if re.match(r"^(OK|FAILED)\b", l)]
    expect(len(final) == 1 and final[0].startswith("OK"), f"final status {final}")
    expect(not re.findall(r"^(FAIL|ERROR): ", text, re.M), "no FAIL/ERROR entries")
    skips = sorted(re.findall(r"skipped '([^']*)'", text))
    REC["skips"] = {s: skips.count(s) for s in sorted(set(skips))}
    for pat in a.forbid_skip or []:
        hit = [s for s in skips if re.search(pat, s)]
        expect(not hit, f"no skip matching /{pat}/ ({sorted(set(hit))[:3]})")
    REC.update(ran=int(ran[0]) if len(ran) == 1 else None, status="PASS" if not F else "FAIL")


# ----------------------------------------------------------------------------- probes and controls

def producers_ok(a, allowed=(0,)):
    codes = getattr(a, "producer_exit", None)
    if not expect(codes is not None and len(codes) > 0, "producer exit status(es) supplied"):
        return False
    REC["producer_exit"] = codes
    return expect(all(c in allowed for c in codes), f"producer exit status(es) {codes} in {list(allowed)}")


PROBE_FIELDS = ("id", "requirement", "hypothesis", "expected", "outcome", "observed")
PROBE_OUTCOMES = ("HANDLED", "DEFECT_REPRODUCED", "BOUNDARY", "SKIPPED", "PROBE_ERROR")


def _probe_doc(p):
    d = strict(p)
    ids = [x["id"] for x in d["probes"]]
    expect(len(ids) == len(set(ids)), f"{p}: probe IDs unique")
    return d, {x["id"]: x for x in d["probes"]}


def _complete(d, label):
    """Records complete: every probe carries every field, known outcomes, summary equal to the records."""
    incomplete = [x.get("id") for x in d["probes"] if any(f not in x for f in PROBE_FIELDS)]
    expect(not incomplete, f"{label}: every probe record complete ({incomplete})")
    unknown = sorted({x.get("outcome") for x in d["probes"]} - set(PROBE_OUTCOMES))
    expect(not unknown, f"{label}: outcomes in the vocabulary ({unknown})")
    counts = {k: sum(x.get("outcome") == k for x in d["probes"]) for k in PROBE_OUTCOMES}
    expect(d.get("summary") == counts, f"{label}: summary {d.get('summary')} equals the records {counts}")


def _probe_amendments(roster_path):
    """Candidate probe expectations registered by roster amendments (AMENDMENT-002: P-003)."""
    out = {}
    for am in strict(roster_path).get("amendments", []):
        for pid, e in am.get("probe_expectations", {}).items():
            out[pid] = dict(e, amendment=am["id"])
    return out


def c_probes(a):
    new, n = _probe_doc(a.new)
    rec, r = _probe_doc(a.recorded)
    _complete(new, "new run")
    errors = sorted(i for i, x in n.items() if x["outcome"] == "PROBE_ERROR")
    if a.target == "candidate" and errors:
        # the one registered exception: exit 1 exactly when the only probe error is an amended one with its signature
        producers_ok(a, allowed=(1,))
        expect(set(errors) <= set(_probe_amendments(a.roster)), f"probe errors {errors} are all registered by an amendment")
    else:
        producers_ok(a)
    expect(set(n) == set(r) and len(n) == 33, f"probe ID set equals the 33 recorded (missing {sorted(set(r) - set(n))}, extra {sorted(set(n) - set(r))})")
    amended = _probe_amendments(a.roster) if a.target == "candidate" else {}
    changes = dict(REGISTERED_PROBE_CHANGES, **{i: e["candidate_class"] for i, e in amended.items()})
    for i, e in amended.items():  # a registered probe error must carry exactly its registered signature
        tb = str((n.get(i) or {}).get("observed", {}).get("traceback", ""))
        expect(all(sig in tb for sig in e["signature"]), f"{i}: {e['candidate_class']} carries the signature registered by {e['amendment']} {e['signature']}")
    unexpected = [i for i, x in n.items() if x["outcome"] in ("PROBE_ERROR", "SKIPPED") and i not in amended]
    expect(not unexpected, f"no probe error or skip beyond the registered ones ({unexpected})")
    want = {i: (changes.get(i, x["outcome"]) if a.target == "candidate" else x["outcome"]) for i, x in r.items()}
    diff = sorted((i, want[i], n[i]["outcome"]) for i in set(n) & set(r) if n[i]["outcome"] != want[i])
    expect(not diff, f"classes as registered for the {a.target} (unexpected: {diff})")
    REC["classes"] = {i: n[i]["outcome"] for i in sorted(n)}
    REC["changed_from_004a"] = {i: (r[i]["outcome"], n[i]["outcome"]) for i in sorted(set(n) & set(r)) if n[i]["outcome"] != r[i]["outcome"]}
    REC["status"] = ("REGISTERED_CHANGES_ONLY" if a.target == "candidate" else "004A_CLASSES") if not F else "UNEXPECTED"


def c_versioned(a):
    producers_ok(a)
    d, n = _probe_doc(a.new)
    reg = {"P-006/004B-1": {"maps_to": "P-006", "baseline": "UNSUPPORTED_OPTION", "candidate": "HANDLED"},
           "P-017/004B-1": {"maps_to": "P-017", "baseline": "UNSUPPORTED_OPTION", "candidate": "HANDLED"}}
    for am in strict(a.roster).get("amendments", []):
        reg.update(am.get("added_versioned_probes", {}))
    expect(set(n) == set(reg), f"versioned probe set {sorted(n)} == registered {sorted(reg)}")
    for i, e in reg.items():
        x = n.get(i, {})
        expect(x.get("maps_to") == e["maps_to"], f"{i} maps to {e['maps_to']}")
        expect(x.get("outcome") == e[a.target], f"{i}: {x.get('outcome')} == {e[a.target]}")
    REC["classes"] = {i: x["outcome"] for i, x in n.items()}
    REC["status"] = "AS_REGISTERED" if not F else "UNEXPECTED"


def c_controls(a):
    producers_ok(a)
    d = strict(a.results)
    roster = strict(a.roster)
    reg = {c["id"]: c for c in roster["controls"] if c["gate"] in ("B1", "B2", "B3", "B4", "B5")}
    expect(d.get("target") == a.target, f"results are for the {a.target}")
    expect(d.get("roster_sha256") == sha_file(a.roster), "results name the registered roster's digest")
    expect(not d.get("roster_mismatch"), f"harness and roster agree on control IDs ({d.get('roster_mismatch')})")
    got = [c["id"] for c in d["controls"]]
    expect(sorted(got) == sorted(reg) and len(got) == len(set(got)), f"every registered control recorded exactly once ({len(got)} of {len(reg)})")
    for c in d["controls"]:
        want = reg.get(c["id"], {}).get("expected", {}).get(a.target)
        if want == "N/A":
            expect(c["result"] == "NOT_APPLICABLE", f"{c['id']}: not applicable")
        else:
            expect(c["result"] == "PASS" and c.get("token") == want, f"{c['id']}: token {c.get('token')} == registered {want}")
    REC["summary"] = d.get("summary")
    REC["status"] = "PASS" if not F else "FAIL"


def c_legacy(a):
    producers_ok(a)
    x, y = Path(a.a).read_bytes(), Path(a.b).read_bytes()
    expect(x == y, "legacy CLI records identical (exit codes, normalised stdout and report digests)")
    REC["status"] = "IDENTICAL" if not F else "DIFFERS"


def c_interfaces(a):
    producers_ok(a)
    x, y = strict(a.a), strict(a.b)
    added = {}
    for m, v in x["modules"].items():
        w = y["modules"].get(m, {})
        expect("import_error" not in w, f"{m} imports")
        miss = sorted(set(v.get("names", [])) - set(w.get("names", [])))
        expect(not miss, f"{m}: no public name removed ({miss})")
        for k, f in v.get("dataclass_fields", {}).items():
            g = w.get("dataclass_fields", {}).get(k, [])
            expect(g[:len(f)] == f, f"{m}.{k}: fields keep their order and gain only trailing ones ({f} -> {g})")
        for k, p in v.get("parameters", {}).items():
            q = w.get("parameters", {}).get(k)
            expect(q is not None and q[:len(p)] == p, f"{m}.{k}: parameters keep their order and gain only trailing ones")
        add = sorted(set(w.get("names", [])) - set(v.get("names", [])))
        if add:
            added[m] = add

    def walk(u, v, path):
        rem = sorted(set(u["options"]) - set(v["options"]))
        expect(not rem, f"{path}: no option removed ({rem})")
        new = sorted(set(v["options"]) - set(u["options"]))
        if new:
            added[path] = new
        for s, sub in u.get("subcommands", {}).items():
            if expect(s in v.get("subcommands", {}), f"{path} {s}: subcommand kept"):
                walk(sub, v["subcommands"][s], f"{path} {s}")
    for c in x["cli"]:
        walk(x["cli"][c], y["cli"][c], c)
    REC["added"] = added
    REC["status"] = "SUPERSET" if not F else "NOT_SUPERSET"


def c_workspaces(a):
    producers_ok(a)
    d = strict(a.verified)
    expect(d.get("status") == "RECOMPUTE_IDENTICAL", f"status {d.get('status')}")
    expect(sorted(w["name"] for w in d["workspaces"]) == ["arithmetic", "comparison", "evidence", "lean"], "all four example workspaces")
    expect(all(w.get("identical") for w in d["workspaces"]), "every workspace verifies and recomputes byte-for-byte")
    expect(d.get("made_by_sdk") == "0.1.0.dev3", f"made by the baseline SDK ({d.get('made_by_sdk')})")
    REC["status"] = "RECOMPUTE_IDENTICAL" if not F else "DIFFERS"


def c_replay(a):
    text = Path(a.log).read_text(errors="replace")
    expect(a.exit == 0, f"replay.sh exit {a.exit} == 0")
    expect(bool(re.search(r"^== REPLAY PASS$", text, re.M)), "REPLAY PASS with kernel steps (not the skipped variant)")
    for s in ("formal artifacts and kernel-check record: IDENTICAL", "committed workspace: IDENTICAL", "rebuild: IDENTICAL", RV004_DIGEST):
        expect(s in text, f"replay output contains {s[:60]!r}")
    REC["status"] = "PASS" if not F else "FAIL"


def c_wheels(a):
    def inv(d):
        return {p.name: sha_file(p) for p in sorted(Path(d).glob("*.whl"))}
    x, y = inv(a.a), inv(a.b)
    expect(len(x) == 3 and x == y, f"three wheels, byte-identical across two builds ({sorted(x)})")
    names = sorted(x)
    expect(any(n.startswith("rlt_rv-0.4.0+sdk004b-") for n in names) and any(n.startswith("rlt_sdk-0.1.0.dev4-") for n in names)
           and any(n.startswith("rlt_studio-0.1.0.dev2-") for n in names), "candidate release labels")
    REC.update(wheels=x, status="PASS" if not F else "FAIL")


# ----------------------------------------------------------------------------- correction 001: further stage checks

def c_inventories(a):
    root = Path(a.root)
    v = Path(root, "docs/evidence/rlt-sdk-004a/addendum-001/verify.py")
    runs = {
        "004a": [sys.executable, "-I", str(v), "inventory", str(root), "docs/evidence/rlt-sdk-004a/SHA256SUMS", "--pin",
                 "2f5474d88c4ff0af29bde3bd92019810ce1ec232d75e03d75ad02f046882cc0c", "--cover", "docs/RLT-SDK-004A-AUDIT.md",
                 "docs/RLT-SDK-004A-REMEDIATION-PLAN.md", "docs/RLT-SDK-004A-SEMANTIC-POLICY-PROPOSAL.md", "docs/evidence/rlt-sdk-004a",
                 "--exclude", "docs/evidence/rlt-sdk-004a/addendum-001"],
        "addendum": [sys.executable, "-I", str(v), "inventory", str(root), "docs/evidence/rlt-sdk-004a/addendum-001/SHA256SUMS", "--cover",
                     "docs/RLT-SDK-004A-ADDENDUM-001.md", "docs/RLT-SDK-004A-SEMANTIC-POLICY-AMENDMENT-001.md", "docs/evidence/rlt-sdk-004a/addendum-001"],
    }
    for name, argv in runs.items():
        cp = subprocess.run(argv, capture_output=True, text=True)
        expect(cp.returncode == 0, f"{name} inventory verifies (exit {cp.returncode}; {cp.stdout.strip().splitlines()[-1:]})")
    # the 004B evidence inventory of 8603422: pinned, and every listed file unchanged (later files may be added)
    p = root / "docs/evidence/rlt-sdk-004b/SHA256SUMS"
    expect(sha_file(p) == PREVIOUS_004B_SUMS, f"previous 004B evidence inventory digest {sha_file(p)[:16]}… == pinned {PREVIOUS_004B_SUMS[:16]}…")
    n = bad_n = 0
    for line in p.read_text().splitlines():
        if not line or line.startswith("#"):
            continue
        d, rel = line.split("  ", 1)
        n += 1
        f = root / rel
        if not (f.is_file() and not f.is_symlink() and sha_file(f) == d):
            bad_n += 1
            bad(f"previous 004B evidence file altered or missing: {rel}")
    expect(n == 184 and bad_n == 0, f"previous 004B evidence: {n - bad_n} of {n} listed files unchanged")
    REC["status"] = "PASS" if not F else "FAIL"


PREVIOUS_004B_SUMS = "69929d9426e36afe1c79f9569347af5d9f37fd729f0dcccfea3ba89ca6a55bfa"  # docs/evidence/rlt-sdk-004b/SHA256SUMS at 8603422


def c_kernels(a):
    out = Path(a.out)
    REC["kernels"] = {}
    for name in ("rlt", "rv", "audit"):
        p = out / "records" / f"kernel-{name}.json"
        if not expect(p.is_file(), f"kernel record {name} present"):
            continue
        r = strict(p)
        expect(r.get("status") == "PASS" and not r.get("failures"), f"kernel {name} verified ({r.get('status')})")
        expect(bool(r.get("commit")) and bool(r.get("observed_executable_sha256")), f"kernel {name} identity recorded")
        REC["kernels"][name] = {k: r.get(k) for k in ("commit", "observed_executable_sha256", "executable_identity")}
    REC["status"] = "PASS" if not F else "FAIL"


def c_offline_install(a):
    producers_ok(a)  # pip install --no-index, pip check
    r = strict(a.installed)
    expect(r.get("status") == "PASS" and not r.get("failures"), f"installed record PASS ({r.get('status')})")
    REC["distributions"] = r.get("distributions")
    REC["status"] = "PASS" if not F else "FAIL"


def c_cli(a):
    b = Path(a.bin)
    for name, ok_ in (("rlt-rv", lambda t: t == "rlt-rv 0.4.0"), ("rlt-sdk", lambda t: t.startswith("rlt-sdk 0.1.0.dev4 "))):
        cp = subprocess.run([str(b / name), "--version"], capture_output=True, text=True, timeout=60)
        first = ((cp.stdout or cp.stderr).strip().splitlines() or [""])[0]
        expect(cp.returncode == 0 and ok_(first), f"{name} --version exit {cp.returncode}: {first[:60]}")
        REC.setdefault("versions", {})[name] = first
    cp = subprocess.run([str(b / "rlt-studio"), "--help"], capture_output=True, text=True, timeout=60)
    expect(cp.returncode == 0, f"rlt-studio --help exit {cp.returncode}")
    cp = subprocess.run([str(b / "python"), "-I", "-c", "import rlt_studio; print(rlt_studio.__version__)"], capture_output=True, text=True)
    expect(cp.returncode == 0 and cp.stdout.strip() == "0.1.0.dev2", f"rlt_studio.__version__ {cp.stdout.strip()}")
    REC["status"] = "PASS" if not F else "FAIL"


def c_discovery(a):
    producers_ok(a)
    r = strict(a.discovery)
    expect(r.get("phase") == a.phase and r.get("expected") == a.phase and r.get("as_expected") is True and r.get("problems") == [],
           f"discovery {a.phase}: as expected ({r.get('as_expected')}, problems {r.get('problems')})")
    REC["discovery"] = {k: r.get(k) for k in ("format", "phase", "expected", "as_expected", "problems")}
    REC["status"] = "PASS" if not F else "FAIL"


def c_present(a):
    producers_ok(a)  # discovery
    r = strict(a.discovery)
    expect(r.get("phase") == "present" and r.get("as_expected") is True and r.get("problems") == [], f"discovery proves presence ({r.get('problems')})")
    for p in a.suites:
        r = strict(p)
        expect(r.get("check") == "suite" and r.get("status") == "PASS" and not r.get("failures"), f"{Path(p).name}: suite PASS")
    REC["status"] = "PASS" if not F else "FAIL"


def _run_ok(argv) -> str | None:
    try:
        cp = subprocess.run(argv, capture_output=True, text=True, timeout=60)
    except Exception as exc:
        bad(f"{argv[0]}: {exc}")
        return None
    out = (cp.stdout or cp.stderr).strip()
    if not expect(cp.returncode == 0 and out, f"{' '.join(argv[:3])} -> exit {cp.returncode}"):
        return None
    return out.splitlines()[0]


def _stage_status(out: Path) -> dict:
    rows = {}
    for line in (out / "stages.tsv").read_text().splitlines()[1:]:
        f = line.split("\t")
        if len(f) == 4:
            rows[f[0]] = f[1]
    return rows


def c_identities(a):
    import platform
    out, root = Path(a.out), Path(a.root)
    ids: dict = {}
    head, tree = git(root, "rev-parse", "HEAD"), git(root, "rev-parse", "HEAD^{tree}")
    ids["candidate"] = {"commit": head, "tree": tree}
    rec = out / "records" / "B0-IDENTITY.json"
    if expect(rec.is_file(), "identity stage record present"):
        r = strict(rec)
        expect((r.get("head"), r.get("tree")) == (head, tree), f"candidate commit and tree equal the identity stage's ({r.get('head')})")
    ids["host"] = {"platform": platform.platform(), "machine": platform.machine(), "python": platform.python_version()}
    ids["tools"] = {"git": _run_ok(["git", "--version"]), "rustc": _run_ok(["rustc", "--version"]), "cargo": _run_ok(["cargo", "--version"]),
                    "pip": _run_ok([a.python, "-m", "pip", "--version"]), "python": _run_ok([a.python, "--version"])}
    ids["kernels"] = {}
    for name in ("rlt", "rv", "audit"):
        p = out / "records" / f"kernel-{name}.json"
        if expect(p.is_file(), f"kernel record {name}"):
            r = strict(p)
            ok_ = r.get("status") == "PASS" and r.get("commit") and r.get("observed_executable_sha256")
            expect(bool(ok_), f"kernel {name}: verified commit and observed digest")
            ids["kernels"][name] = {k: r.get(k) for k in ("commit", "observed_executable_sha256", "executable_identity", "cargo_lock_sha256", "rustc")}
    for key, name in (("baseline", "B0-BASELINE-INSTALL"), ("candidate", "B7-05-OFFLINE-INSTALL")):
        p = out / "records" / f"{name}.json"
        if expect(p.is_file(), f"{name} record"):
            d = strict(p).get("distributions")
            expect(isinstance(d, dict) and len(d) == 3, f"{key} distributions recorded ({d})")
            ids.setdefault("distributions", {})[key] = d
    p = out / "records" / "B7-05-WHEELS.json"
    if expect(p.is_file(), "wheel record"):
        w = strict(p).get("wheels") or {}
        expect(len(w) == 3, f"three wheel digests ({sorted(w)})")
        ids["wheels"] = w
    stages = _stage_status(out)
    ids["backends"] = {"stage": stages.get("B7-08-BACKENDS-PRESENT")}
    if stages.get("B7-08-BACKENDS-PRESENT") == "PASS":
        for name, path in (("oxilean_verify", a.oxilean), ("oxilean_provenance", a.oxilean_provenance),
                           ("nanoda_pinned", a.nanoda_pinned), ("nanoda_patched", a.nanoda_patched)):
            if expect(bool(path) and Path(path).is_file(), f"backend {name} present"):
                ids["backends"][name] = {"path": path, "sha256": sha_file(path)}
        for name, path in (("nanoda_pinned", a.nanoda_pinned), ("nanoda_patched", a.nanoda_patched)):
            prov = Path(path or "/nonexistent").parent / "nanoda-provenance.json"
            if expect(prov.is_file(), f"{name} provenance present"):
                ids["backends"][name]["provenance_sha256"] = sha_file(prov)
    ids["browser"] = {"stage": stages.get("B7-04-BROWSER")}
    if stages.get("B7-04-BROWSER") == "PASS":
        env = {}
        if expect(bool(a.browser_env) and Path(a.browser_env).is_file(), "browser environment file"):
            for k, v in re.findall(r"(\w+)='([^']*)'", Path(a.browser_env).read_text()):
                env[k] = v
        exe = env.get("RLT_STUDIO_CHROMIUM")
        if expect(bool(exe) and Path(exe).is_file(), "test browser executable"):
            ids["browser"].update(executable=exe, sha256=sha_file(exe), version=_run_ok([exe, "--version"]))
    expect(all(v for v in ids["tools"].values()), "every tool identity obtained")
    (out / "identities.json").write_text(json.dumps(ids, indent=1, sort_keys=True) + "\n")
    REC["identities"] = ids
    REC["status"] = "COMPLETE" if not F else "INCOMPLETE_IDENTITY"


# ----------------------------------------------------------------------------- seal

UNSEALED_DIRS = ("baseline-venv", "candidate-venv", "baseline-src", "browser", "kernel", "format1/ws", "format1/materials")
UNSEALED_FILES = ("SHA256SUMS", "seal.json", "final.json")  # the seal's own records, written after it


def _sealable(out: Path) -> list[str]:
    files = []
    for dp, dns, fns in os.walk(out, followlinks=False):
        rel_dir = Path(dp).relative_to(out).as_posix()
        dns[:] = [d for d in dns if (f"{rel_dir}/{d}" if rel_dir != "." else d) not in UNSEALED_DIRS and d != "__pycache__"]
        for fn in fns:
            rel = Path(dp, fn).relative_to(out).as_posix()
            if rel not in UNSEALED_FILES:
                files.append(rel)
    return sorted(files)


def c_seal(a):
    out = Path(a.out)
    files = _sealable(out)
    lines = [f"{sha_file(out / f)}  {f}" for f in files if not (out / f).is_symlink()]
    expect(len(lines) == len(files), "no symbolic link among the sealed files")
    (out / "SHA256SUMS").write_text("\n".join(lines) + "\n")
    REC.update(files=len(lines), status="SEALED" if not F else "NOT_SEALED")


def c_finalize(a):
    out = Path(a.out)
    # 1. the summary is recomputed from the stage table and must equal the recorded one
    rec = strict(out / "summary.json")
    global F
    saved, F = F, []
    again = _summarize(out / "stages.tsv", rec.get("partial", False))
    sub_failures, F = F, saved
    keys = ("overall", "exit", "stages", "missing", "failed", "open")
    if sub_failures:
        again.update(overall="FAIL", exit=1)
    expect({k: again.get(k) for k in keys} == {k: rec.get(k) for k in keys},
           f"summary.json equals the summary recomputed from stages.tsv ({again.get('overall')} vs {rec.get('overall')})")
    # 2. the seal: present, well formed, complete, every digest matching
    sums = out / "SHA256SUMS"
    listed = {}
    if expect(sums.is_file(), "SHA256SUMS present"):
        for n, line in enumerate(sums.read_text().splitlines(), 1):
            m = re.fullmatch(r"([0-9a-f]{64})  (\S(?:.*\S)?)", line)
            if not m or m.group(2).startswith("/") or ".." in m.group(2).split("/") or m.group(2) in listed:
                bad(f"SHA256SUMS:{n}: malformed, unsafe or duplicate entry")
                continue
            listed[m.group(2)] = m.group(1)
    present = set(_sealable(out))
    expect(not sorted(present - set(listed)), f"every sealable file is sealed (unlisted {sorted(present - set(listed))[:5]})")
    expect(not sorted(set(listed) - present), f"every sealed file is present (absent {sorted(set(listed) - present)[:5]})")
    altered = sorted(f for f in set(listed) & present if sha_file(out / f) != listed[f])
    expect(not altered, f"sealed digests match ({altered[:5]})")
    # identities.json exists once B8-IDENTITIES ran; a run without that stage is INCOMPLETE through the summary
    required = {"stages.tsv", "summary.json"} | {f"records/{s}.json" for s in again.get("stages", {})}
    if "B8-IDENTITIES" in again.get("stages", {}):
        required.add("identities.json")
    expect(required <= set(listed), f"stage table, summary, identities and every stage record sealed (missing {sorted(required - set(listed))[:5]})")
    seal_ok = not F
    final = rec.get("exit") if seal_ok and rec.get("exit") in (0, 1, 3) else 1
    doc = {"summary_overall": rec.get("overall"), "summary_exit": rec.get("exit"), "seal": "VERIFIED" if seal_ok else "FAILED",
           "sealed_files": len(listed), "manifest_sha256": sha_file(sums) if sums.is_file() else None,
           "overall": {0: "PASS", 1: "FAIL", 3: "INCOMPLETE"}[final], "exit": final}
    REC.update(doc, status=doc["overall"])
    print(f"final {doc['overall']} (exit {final}); seal {doc['seal']}")
    return final


# ----------------------------------------------------------------------------- summary

# stage -> (check that must have produced its record, statuses that establish PASS)
STAGE_CHECKS = {
    "B0-IDENTITY": ("identity", ("PASS",)),
    "B0-INVENTORIES": ("inventories", ("PASS",)),
    "B0-KERNELS": ("kernels", ("PASS",)),
    "B0-BASELINE-INSTALL": ("installed", ("PASS",)),
    "B0-BASELINE-PROBES": ("probes", ("004A_CLASSES",)),
    "B0-BASELINE-CONTROLS": ("controls", ("PASS",)),
    "B6-07-CHANGED-FILES": ("changed-files", ("MATCHES_REGISTERED",)),
    "B6-04-UNCHANGED": ("unchanged", ("UNCHANGED",)),
    "B7-05-WHEELS": ("wheels", ("PASS",)),
    "B7-05-OFFLINE-INSTALL": ("offline-install", ("PASS",)),
    "B7-06-CLI": ("cli", ("PASS",)),
    "B1-B5-CANDIDATE-CONTROLS": ("controls", ("PASS",)),
    "B6-01-ORIGINAL-PROBES": ("probes", ("REGISTERED_CHANGES_ONLY",)),
    "B6-02-VERSIONED-PROBES": ("versioned", ("AS_REGISTERED",)),
    "B6-03-REPLAY": ("replay", ("PASS",)),
    "B6-05-FORMAT1-WORKSPACES": ("workspaces", ("RECOMPUTE_IDENTICAL",)),
    "B6-06-LEGACY-CLI": ("legacy", ("IDENTICAL",)),
    "B6-08-INTERFACES": ("interfaces", ("SUPERSET",)),
    "B7-01-RLTRV-SUITE": ("suite", ("PASS",)),
    "B7-02-SDK-SUITE": ("suite", ("PASS",)),
    "B7-03-STUDIO-SUITES": ("suite", ("PASS",)),
    "B7-07-BACKENDS-ABSENT": ("discovery", ("PASS",)),
    "B7-08-BACKENDS-PRESENT": ("present", ("PASS",)),
    "B7-04-BROWSER": ("suite", ("PASS",)),
    "B8-IDENTITIES": ("identities", ("COMPLETE",)),
}
STAGES = tuple(STAGE_CHECKS)
OPTIONAL = ("B7-04-BROWSER", "B7-08-BACKENDS-PRESENT")  # registered PASS_OR_UNAVAILABLE
HEADER = "stage\tstatus\trecord\tdetail"
STATUSES = ("PASS", "FAIL", "UNAVAILABLE")


def need(cond, msg):
    """Like expect, but silent when the condition holds (the summarizer checks many rows)."""
    if not cond:
        bad(msg)
    return cond


def _summarize(stages_path: Path, partial: bool) -> dict:
    """Pure summary of a stage table; failures go to F. Never trusts a row without an established record."""
    out = stages_path.parent.resolve()
    lines = stages_path.read_text(encoding="utf-8").split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    need(bool(lines) and lines[0] == HEADER, f"stage table header is exactly {HEADER!r}")
    seen: dict = {}
    for n, line in enumerate(lines[1:], 2):
        f = line.split("\t")
        if not need(len(f) == 4 and all(x == x.strip() and x for x in f[:3]), f"stages.tsv:{n}: four non-empty fields"):
            continue
        sid, status, record, _detail = f
        if not need(sid in STAGE_CHECKS, f"stages.tsv:{n}: registered stage ({sid})"):
            continue
        if not need(sid not in seen, f"stages.tsv:{n}: {sid} recorded once"):
            seen[sid] = "FAIL"
            continue
        if not need(status in STATUSES, f"stages.tsv:{n}: {sid} status {status!r} in {STATUSES}"):
            seen[sid] = "FAIL"
            continue
        if status == "UNAVAILABLE" and not need(sid in OPTIONAL, f"{sid}: UNAVAILABLE only for {OPTIONAL}"):
            seen[sid] = "FAIL"
            continue
        if status == "PASS":
            check, passing = STAGE_CHECKS[sid]
            established = False
            p = (out / record).resolve() if record != "-" else None
            if not need(p is not None, f"{sid}: PASS names a record"):
                pass
            elif not need(out in p.parents and p.is_file() and not (out / record).is_symlink(), f"{sid}: record {record} is a file inside the run"):
                pass
            else:
                try:
                    r = strict(p)
                except Exception as exc:
                    bad(f"{sid}: record {record} unreadable ({type(exc).__name__})")
                    r = None
                if r is not None:
                    established = all([
                        need(r.get("stage") == sid, f"{sid}: record names stage {r.get('stage')}"),
                        need(r.get("check") == check, f"{sid}: record of check {r.get('check')} == {check}"),
                        need(r.get("failures") == [], f"{sid}: record has no failures"),
                        need(r.get("status") in passing, f"{sid}: record status {r.get('status')} in {passing}"),
                    ])
            status = "PASS" if established else "FAIL"
        seen[sid] = status
    missing = [s for s in STAGES if s not in seen]
    failed = [s for s in STAGES if seen.get(s) == "FAIL"]
    open_ = [s for s in STAGES if seen.get(s) == "UNAVAILABLE"]
    if failed or F:
        overall, code = "FAIL", 1
    elif missing or open_ or partial:
        overall, code = "INCOMPLETE", 3
    else:
        overall, code = "PASS", 0
    return dict(stages={s: seen[s] for s in STAGES if s in seen}, missing=missing, failed=failed, open=open_,
                partial=bool(partial), overall=overall, exit=code)


def c_summarize(a):
    doc = _summarize(Path(a.stages), a.partial)
    if F and doc["overall"] != "FAIL":
        doc.update(overall="FAIL", exit=1)
    REC.update(doc)
    print(f"overall {doc['overall']} (exit {doc['exit']}); failed {doc['failed']}; open {doc['open']}; missing {doc['missing']}")
    REC["status"] = doc["overall"]
    return doc["exit"]


def main(argv=None):
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("identity"); s.add_argument("root")
    s = sp.add_parser("changed-files"); s.add_argument("root"); s.add_argument("roster")
    s = sp.add_parser("unchanged"); s.add_argument("root")
    s = sp.add_parser("kernel"); s.add_argument("dir"); s.add_argument("commit"); s.add_argument("--expect")
    s = sp.add_parser("installed"); s.add_argument("python"); s.add_argument("root"); s.add_argument("--expect-dist", nargs=3)
    s = sp.add_parser("suite"); s.add_argument("log"); s.add_argument("exit", type=int); s.add_argument("ran", type=int); s.add_argument("--forbid-skip", nargs="*")
    s = sp.add_parser("probes"); s.add_argument("new"); s.add_argument("recorded"); s.add_argument("--target", choices=("baseline", "candidate"), required=True)
    s.add_argument("--roster", required=True)
    s = sp.add_parser("versioned"); s.add_argument("new"); s.add_argument("--target", choices=("baseline", "candidate"), required=True)
    s.add_argument("--roster", required=True)
    s = sp.add_parser("controls"); s.add_argument("results"); s.add_argument("roster"); s.add_argument("--target", choices=("baseline", "candidate"), required=True)
    s = sp.add_parser("legacy"); s.add_argument("a"); s.add_argument("b")
    s = sp.add_parser("interfaces"); s.add_argument("a"); s.add_argument("b")
    s = sp.add_parser("workspaces"); s.add_argument("verified")
    s = sp.add_parser("replay"); s.add_argument("log"); s.add_argument("exit", type=int)
    s = sp.add_parser("wheels"); s.add_argument("a"); s.add_argument("b")
    s = sp.add_parser("inventories"); s.add_argument("root")
    s = sp.add_parser("kernels"); s.add_argument("out")
    s = sp.add_parser("offline-install"); s.add_argument("installed")
    s = sp.add_parser("cli"); s.add_argument("bin")
    s = sp.add_parser("discovery"); s.add_argument("discovery"); s.add_argument("--phase", choices=("absent", "present"), required=True)
    s = sp.add_parser("present"); s.add_argument("discovery"); s.add_argument("suites", nargs=3)
    s = sp.add_parser("identities"); s.add_argument("out"); s.add_argument("root"); s.add_argument("--python", required=True)
    for opt in ("--oxilean", "--oxilean-provenance", "--nanoda-pinned", "--nanoda-patched", "--browser-env"):
        s.add_argument(opt, default="")
    s = sp.add_parser("summarize"); s.add_argument("stages"); s.add_argument("--partial", action="store_true")
    s = sp.add_parser("seal"); s.add_argument("out")
    s = sp.add_parser("finalize"); s.add_argument("out")
    for p in sp.choices.values():
        p.add_argument("--record", required=True)
        p.add_argument("--stage", default=None, help="stage ID this record establishes")
        p.add_argument("--producer-exit", type=int, nargs="*", default=None, help="exit statuses of the stage's producers")
    a = ap.parse_args(argv)
    code = None
    if a.stage is not None:
        REC["stage"] = a.stage
        expect(a.stage in STAGE_CHECKS and STAGE_CHECKS[a.stage][0] == a.cmd, f"check {a.cmd} establishes stage {a.stage}")
    try:
        fn = globals()["c_" + a.cmd.replace("-", "_")]
        code = fn(a)
    except Exception as exc:  # any unexpected condition is a failure, never a pass
        bad(f"{a.cmd}: {type(exc).__name__}: {exc}")
    REC.update(check=a.cmd, failures=F)
    Path(a.record).write_text(json.dumps(REC, indent=1, sort_keys=True, default=str) + "\n")
    if a.cmd in ("summarize", "finalize"):
        return code if code is not None and not F else 1
    print(f"{a.cmd}: {'FAILED' if F else 'PASSED'} ({REC.get('status')})")
    return 1 if F else 0


if __name__ == "__main__":
    sys.exit(main())
