"""RLT-SDK-004C fail-closed record checks used by scripts/sdk004c-acceptance.sh (correction 001: null-root classification).

Derived from the SDK-004B Correction 001 checker (validated producer exits, stage records bound to their stage IDs,
strict summarizer, mandatory identity evidence, sealed run). Stage checks follow docs/RLT-SDK-004C-SUPPLEMENT.md.

    python -I check.py SUBCOMMAND ... --record OUT.json [--stage ID] [--producer-exit N ...]

Every subcommand writes a JSON record {check, status, failures, ...} and exits 0 only when its status is the passing
one; any violation, malformed input or unexpected error exits 1 (usage 2).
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

BASE = "c19f3759b5a190001a8c86207ac3e2cc5fd08c7d"           # branch base: the registration of SDK-004C
SOFTWARE_BASELINE = "d620b0badf15be5f614a8456dcaad881ba2bc4e8"  # accepted SDK-004B Correction 001 candidate
REGISTRATION_COMMIT = BASE
SUPPLEMENT_COMMIT = "534858ed67a61a7d52225633b561640fc0b23242"
ANCESTORS = (SOFTWARE_BASELINE, "d3443435e16a553488eb737bcc01393d4b4b0541", "d9a82303b1bea2b2591292abea70db8f35bfdeec", BASE, SUPPLEMENT_COMMIT,
             "a8bf9704cce5c975cdc159e36e2563a92dcd27cc", "3ae2396f5a3261c00d5b8eda68891d08f7cfc108")
REGISTERED_ROSTER_SHA256 = "2a547435b36f3787fac67d59bff16ddbd86ca9a4fc276c70bf4ea039982a9b1e"  # after supplement amendment 001
ROSTER_SHA256 = "df6bd046a93160154e5c480490f292b0095faa90d5b1c7ed0e95a85900330639"  # correction 001: + N01-N07, M09
ROSTER_PATH = "docs/evidence/rlt-sdk-004c/correction-001/controls-roster.json"
ADDED_FIXTURES = ["N01", "N02", "N03", "N04", "N05", "N06", "N07"]
ADDED_MUTANTS = ["M09"]
PREVIOUS_CANDIDATE = "ad6d366b25d74293cf55b9fc061d330bf246313f"
EVIDENCE_COMMIT = "5e64ef7900a6ed53e1efad56ca56155cb57871b2"
CORRECTION_COMMIT = "b08ce9f3398caf105a4abdf9a3d002e78cacca5d"
REPRODUCTION_COMMIT = "bf7f79d72c1bb53474d5b13d3afc8414b29f8178"
PREVIOUS_004C_SUMS = "3a004850be7a818532700c4a9afb1aeef5971ac80e5fe877154c80498a8a6973"  # docs/evidence/rlt-sdk-004c/SHA256SUMS at 5e64ef7
CORRECTION_BOUNDARY = ("sdk/src/rlt_sdk/workspace/semantic.py", "sdk/tests/test_sdk004c.py", "scripts/sdk004c-acceptance.sh",
                       "docs/RLT-SDK-004C-EVIDENCE.md", "docs/RLT-SDK-004C-CORRECTION-001.md", "docs/evidence/rlt-sdk-004c/*")
ANCESTORS = ANCESTORS + (PREVIOUS_CANDIDATE, EVIDENCE_COMMIT, CORRECTION_COMMIT, REPRODUCTION_COMMIT)
OUTCOME_SPEC_SHA256 = "dc77329df900cfbcdd7ae556afd5290df44db9af3913b699e7d40da5cc05ec0c"
RV004_DIGEST = "7afbdb9fbcc2463b354b20d96df6b868f9fd4cd6b4b4c7241e8b38bd5e306b63"
REGISTERED_POLICIES = {  # supplement section 3.4
    "rlt-sdk.stable.op-001@1.0.0.json": "c8b58736498134dff59ec246be1390ca9f3d6abe1bb8b18f876f4a1d7b3dd269",
    "rlt-sdk.stable.op-002@1.0.0.json": "520b11ba413ba39d2d3c26bcae59ce821b1dd86224e05e1c9808896c68ae1b36",
    "rlt-sdk.stable.op-003-verify@1.0.0.json": "7a485595642909098030e8bcbf4c9080913f2efcf8bf3beadb359399c83f900f",
    "rlt-sdk.stable.op-003-compare@1.0.0.json": "867a2650a13711dd684872f6a78b364a1c803f8c5052d6d7abdeda467cbd4264",
    "rlt-sdk.stable.op-003-correspond@1.0.0.json": "c91d1eb0bbc5cd7f0056a2fcf9eb1d974258ff1fc5207bdeddcb46420c1fb143",
    "rlt-sdk.stable.op-004@1.0.0.json": "aa179df58ec8dbf5184b7c2f545452b1e086f4abfc3268c311b573ee477fe7df",
    "rlt-sdk.stable.op-005@1.0.0.json": "f24a1f2a3b606a335302b55bb1c2adabe162770674cdbd24b6bd6a68d0669a63",
}
CHANGE_BOUNDARY = (  # supplement section 11 and amendment 002
    "sdk/src/rlt_sdk/workspace/__init__.py", "sdk/src/rlt_sdk/workspace/core.py", "sdk/src/rlt_sdk/workspace/model.py",
    "sdk/src/rlt_sdk/workspace/package.py", "sdk/src/rlt_sdk/workspace/render.py", "sdk/src/rlt_sdk/workspace/cli.py",
    "sdk/src/rlt_sdk/workspace/semantic.py", "sdk/src/rlt_sdk/workspace/schemas-2/*.schema.json", "sdk/src/rlt_sdk/workspace/policies/*.json",
    "pyproject.toml", "sdk/pyproject.toml", "sdk/src/rlt_sdk/_pins.py", "studio/pyproject.toml", "studio/src/rlt_studio/__init__.py",
    "sdk/tests/test_sdk004c.py", "studio/tests/test_sdk004c.py", "studio/tests/test_server.py", "scripts/sdk004c-acceptance.sh",
    "docs/RLT-SDK-004C-*", "docs/evidence/rlt-sdk-004c/*")
UNCHANGED_TREES = ("formal", "spec", "examples", "backends", ".github", "docs/DECISION_TABLE.md", "src", "tests", "sdk/scripts",
                   "sdk/src/rlt_sdk/demos", "sdk/src/rlt_sdk/workspace/schemas", "sdk/src/rlt_sdk/workspace/examples",
                   "sdk/src/rlt_sdk/workspace/ops.py", "sdk/src/rlt_sdk/workspace/_io.py", "sdk/src/rlt_sdk/workspace/examples.py",
                   "sdk/src/rlt_sdk/__init__.py", "sdk/src/rlt_sdk/__main__.py", "sdk/src/rlt_sdk/cli.py", "sdk/src/rlt_sdk/client.py",
                   "sdk/src/rlt_sdk/correspondence.py", "sdk/src/rlt_sdk/discovery.py", "sdk/src/rlt_sdk/doctor.py", "sdk/src/rlt_sdk/lean_backends.py",
                   "sdk/src/rlt_sdk/lean_cli.py", "sdk/src/rlt_sdk/results.py", "sdk/src/rlt_sdk/_process.py", "sdk/tests/test_workspace.py",
                   "sdk/tests/test_sdk.py", "sdk/tests/test_sdk004b.py", "sdk/tests/test_correspondence.py", "sdk/tests/test_lean_backends.py",
                   "sdk/tests/test_backend_isolation.py", "studio/src/rlt_studio/static", "studio/tests/common.py", "studio/tests/test_workflows.py",
                   "studio/tests/test_backends.py", "studio/tests/test_browser.py", "studio/tests/browser-setup.sh")
BASELINE_DIST = ("0.4.0+sdk004b", "0.1.0.dev4", "0.1.0.dev2")
CANDIDATE_DIST = ("0.4.0+sdk004c", "0.1.0.dev5", "0.1.0.dev3")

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
    sw = git(root, "diff", "--name-only", SOFTWARE_BASELINE, BASE, "--", ".", ":(exclude)docs")
    expect(not sw, f"the branch base carries the accepted software unchanged ({sw.splitlines()[:5]})")
    expect(not git(root, "diff", "--name-only", BASE, "HEAD", "--", "docs/RLT-SDK-004C-REGISTRATION.md"), "registration unchanged since its commit")
    expect(_only_appended(root, "docs/RLT-SDK-004C-SUPPLEMENT.md"), "supplement unchanged except for appended amendments (and the roster digest line)")
    expect(not git(root, "diff", "--name-only", SUPPLEMENT_COMMIT, "HEAD", "--", "docs/evidence/rlt-sdk-004c/registered/policies"),
           "registered policy files unchanged since the supplement")
    rp = Path(root, "docs/evidence/rlt-sdk-004c/controls-roster.json")
    expect(sha_file(rp) == REGISTERED_ROSTER_SHA256, f"registered roster digest {sha_file(rp)[:16]}… == amendment 001's {REGISTERED_ROSTER_SHA256[:16]}…")
    expect(not git(root, "diff", "--name-only", CORRECTION_COMMIT, "HEAD", "--", "docs/RLT-SDK-004C-CORRECTION-001.md", ROSTER_PATH,
                   "docs/evidence/rlt-sdk-004c/correction-001/make-roster.py", "docs/evidence/rlt-sdk-004c/correction-001/controls.py"),
           "correction 001 registration, roster and harness unchanged since their commit")
    cp_ = Path(root, ROSTER_PATH)
    expect(sha_file(cp_) == ROSTER_SHA256, f"correction roster digest {sha_file(cp_)[:16]}… == registered {ROSTER_SHA256[:16]}…")
    reg_, cor = strict(rp), strict(cp_)
    n0 = len(reg_["fixtures"])
    expect(cor["fixtures"][:n0] == reg_["fixtures"] and [f["id"] for f in cor["fixtures"][n0:]] == ADDED_FIXTURES
           and cor["mutants"][:len(reg_["mutants"])] == reg_["mutants"] and [m["id"] for m in cor["mutants"][len(reg_["mutants"]):]] == ADDED_MUTANTS
           and dict(cor, fixtures=None, mutants=None) == dict(reg_, fixtures=None, mutants=None),
           "correction roster = registered roster with exactly N01-N07 and M09 appended")
    old = json.loads(git(root, "show", f"{SUPPLEMENT_COMMIT}:docs/evidence/rlt-sdk-004c/controls-roster.json"))
    new = strict(rp)
    changed = sorted(f["id"] for f, g in zip(old["fixtures"], new["fixtures"]) if f != g)
    rest_old, rest_new = dict(old, fixtures=None), dict(new, fixtures=None)
    expect(changed == ["X08"] and rest_old == rest_new and [f["id"] for f in old["fixtures"]] == [f["id"] for f in new["fixtures"]],
           f"roster changed only where amendment 001 records (X08's policy) ({changed})")
    x08o, x08n = (next(f for f in d["fixtures"] if f["id"] == "X08") for d in (old, new))
    expect({k: v for k, v in x08o.items() if k != "policy"} == {k: v for k, v in x08n.items() if k != "policy"}, "X08 inputs and expectation unchanged")
    new = cor
    REC["roster"] = {"sha256": sha_file(cp_), "registered_sha256": sha_file(rp), "added": ADDED_FIXTURES + ADDED_MUTANTS, "controls": sum(len(new[k]) for k in ("fixtures", "policy_refusals", "authority", "current_attempt",
                                                                                  "legacy", "integration")), "amended": changed}
    status = git(root, "status", "--porcelain", "--untracked-files=all")
    expect(not status, f"working tree clean ({status.splitlines()[:5]})")
    REC["status"] = "PASS" if not F else "FAIL"


def _only_appended(root, path):
    old = git(root, "show", f"{SUPPLEMENT_COMMIT}:{path}").splitlines()
    new = Path(root, path).read_text().splitlines()
    if len(new) < len(old):
        return False
    roster_line = [k for k, (x, y) in enumerate(zip(old, new)) if x != y]
    return all("controls-roster.json" in old[k] and "after amendment 001" in new[k] for k in roster_line)


def c_changed_files(a):
    changed = [p for p in git(a.root, "diff", "--name-only", BASE, "HEAD").splitlines() if p]
    REC["changed"] = changed
    unreg = [p for p in changed if not any(fnmatch.fnmatch(p, g) for g in CHANGE_BOUNDARY)]
    expect(not unreg, f"every changed file lies inside the registered change boundary ({len(changed)} changed; outside {unreg})")
    for must in ("sdk/src/rlt_sdk/workspace/semantic.py", "sdk/src/rlt_sdk/workspace/core.py", "scripts/sdk004c-acceptance.sh"):
        expect(must in changed, f"{must} changed")
    since = [p for p in git(a.root, "diff", "--name-only", PREVIOUS_CANDIDATE, "HEAD").splitlines() if p]
    REC["changed_since_previous_candidate"] = since
    out = [p for p in since if not any(fnmatch.fnmatch(p, g) for g in CORRECTION_BOUNDARY)]
    expect(not out, f"since {PREVIOUS_CANDIDATE[:7]} only correction 001's boundary changed (outside: {out})")
    code_ = [p for p in since if p.startswith(("src/", "sdk/src/", "studio/src/"))]
    expect(code_ == ["sdk/src/rlt_sdk/workspace/semantic.py"], f"the correction changes semantic.py and no other source file ({code_})")
    pol = sorted(p.rsplit("/", 1)[1] for p in changed if p.startswith("sdk/src/rlt_sdk/workspace/policies/"))
    expect(pol == sorted(REGISTERED_POLICIES), f"exactly the registered built-in policies added ({pol})")
    REC["status"] = "MATCHES_REGISTERED" if not F else "DIFFERS"


def c_unchanged(a):
    root = a.root
    d = git(root, "diff", "--name-only", BASE, "HEAD", "--", *UNCHANGED_TREES)
    expect(not d, f"registered-unchanged paths untouched ({d.splitlines()[:5]})")
    docs = [p for p in git(root, "diff", "--name-only", "--diff-filter=MDR", BASE, "HEAD", "--", "docs").splitlines() if p
            and not p.startswith(("docs/RLT-SDK-004C-", "docs/evidence/rlt-sdk-004c/"))]
    expect(not docs, f"no earlier document or evidence modified or removed ({docs[:5]})")
    scripts = [p for p in git(root, "diff", "--name-only", "--diff-filter=MDR", BASE, "HEAD", "--", "scripts").splitlines() if p]
    expect(not scripts, f"no existing script modified ({scripts})")
    studio = [p for p in git(root, "diff", "--name-only", BASE, "HEAD", "--", "studio/src").splitlines() if p and p != "studio/src/rlt_studio/__init__.py"]
    expect(not studio, f"Studio source unchanged except its version ({studio})")
    for f, key in (("studio/src/rlt_studio/__init__.py", "__version__"), ("studio/tests/test_server.py", "rlt-sdk=="),
                   ("sdk/src/rlt_sdk/_pins.py", ("SDK_VERSION", "RLT_RV_DISTRIBUTION"))):
        vd = git(root, "diff", BASE, "HEAD", "--", f)
        keys = key if isinstance(key, tuple) else (key,)
        expect(all(not l.startswith(("+", "-")) or l.startswith(("+++", "---")) or any(k in l for k in keys) for l in vd.splitlines()),
               f"{f}: only its version line(s) changed")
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
    """Original 33 audit probes: classes equal to the reference (the accepted SDK-004B candidate's run 4) on either target."""
    new, n = _probe_doc(a.new)
    ref, r = _probe_doc(a.recorded)
    _complete(new, "new run")
    errors = sorted(i for i, x in n.items() if x["outcome"] == "PROBE_ERROR")
    amended = _probe_amendments(a.roster)
    if errors:  # the registered exception (004B amendment 002): exit 1 exactly when the only probe error is P-003 with its signature
        producers_ok(a, allowed=(1,))
        expect(set(errors) <= set(amended), f"probe errors {errors} are all registered by an amendment")
    else:
        producers_ok(a)
    for i, e in amended.items():
        if i in errors:
            tb = str(n[i].get("observed", {}).get("traceback", ""))
            expect(all(sig in tb for sig in e["signature"]), f"{i}: PROBE_ERROR carries the signature registered by {e['amendment']}")
    expect(set(n) == set(r) and len(n) == 33, f"probe ID set equals the 33 recorded")
    unexpected = [i for i, x in n.items() if x["outcome"] in ("PROBE_ERROR", "SKIPPED") and i not in amended]
    expect(not unexpected, f"no probe error or skip beyond the registered ones ({unexpected})")
    diff = sorted((i, r[i]["outcome"], n[i]["outcome"]) for i in set(n) & set(r) if n[i]["outcome"] != r[i]["outcome"])
    expect(not diff, f"classes equal to the reference for the {a.target} (differences: {diff})")
    REC["classes"] = {i: n[i]["outcome"] for i in sorted(n)}
    REC["status"] = "REFERENCE_CLASSES" if not F else "UNEXPECTED"


def c_versioned(a):
    producers_ok(a)
    d, n = _probe_doc(a.new)
    reg = {v["id"]: v for v in strict(a.roster)["versioned_probes"]}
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
    groups = ("fixtures", "policy_refusals", "authority", "current_attempt", "integration", "legacy")
    reg = {c["id"]: (g, c) for g in groups for c in roster[g]}
    want_ids = sorted(set(reg) - {"L-01"})  # L-01 is the legacy-workspaces stage
    expect(d.get("format") == "rlt-sdk-004c/control-results/1" and d.get("target") == a.target, f"results are the harness's for the {a.target}")
    expect(d.get("roster_sha256") == sha_file(a.roster) == ROSTER_SHA256, "results name the registered roster's digest")
    expect(d.get("only") is None, "a full run (no --only selection)")
    got = [c["id"] for c in d["controls"]]
    expect(sorted(got) == want_ids and len(got) == len(set(got)) and d.get("implemented") == want_ids,
           f"every registered control recorded exactly once ({len(got)} of {len(want_ids)})")
    base = {c["id"]: c.get("token") for c in strict(a.baseline_results)["controls"]} if a.baseline_results else None
    legacy = {}
    for c in d["controls"]:
        g, _ = reg.get(c["id"], (None, None))
        if g == "legacy":
            ok_ = c["result"] == "RECORDED"
            legacy[c["id"]] = c.get("token")
            if base is not None:
                ok_ = ok_ and base.get(c["id"]) == c.get("token")
            expect(ok_, f"{c['id']}: legacy observation recorded" + (" and equal to the baseline's" if base is not None else ""))
        else:
            expect(c["result"] == "PASS" and c.get("token") == c.get("expected"), f"{c['id']}: {c['result']} (token {c.get('token')}, expected {c.get('expected')})")
            if a.target == "baseline":
                expect(c.get("expected") == "UNSUPPORTED", f"{c['id']}: the baseline lacks the new contract")
    expect(a.target == "baseline" or base is not None, "the candidate's legacy observations are compared with the baseline's")
    REC.update(summary=d.get("summary"), legacy=legacy)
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
    expect(d.get("made_by_sdk") == BASELINE_DIST[1], f"made by the baseline SDK ({d.get('made_by_sdk')})")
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
    expect(any(n.startswith(f"rlt_rv-{CANDIDATE_DIST[0]}-") for n in names) and any(n.startswith(f"rlt_sdk-{CANDIDATE_DIST[1]}-") for n in names)
           and any(n.startswith(f"rlt_studio-{CANDIDATE_DIST[2]}-") for n in names), "candidate release labels")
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
    p2 = root / "docs/evidence/rlt-sdk-004b/correction-001/SHA256SUMS"
    m = bad2 = 0
    for line in p2.read_text().splitlines():
        if not line or line.startswith("#"):
            continue
        d, rel = line.split("  ", 1)
        m += 1
        f = root / rel
        if not (f.is_file() and not f.is_symlink() and sha_file(f) == d):
            bad2 += 1
            bad(f"004B correction 001 evidence file altered or missing: {rel}")
    expect(sha_file(p2) == CORRECTION_SUMS and m == 217 and bad2 == 0, f"004B correction 001 evidence: {m - bad2} of {m} listed files unchanged (inventory pinned)")
    _listed_unchanged(root, "docs/evidence/rlt-sdk-004c/SHA256SUMS", PREVIOUS_004C_SUMS, "SDK-004C (candidate ad6d366)")
    REC["status"] = "PASS" if not F else "FAIL"


def _listed_unchanged(root, rel_sums, pinned, label):
    p = Path(root, rel_sums)
    m = bad_n = 0
    for line in p.read_text().splitlines():
        if not line or line.startswith("#"):
            continue
        d, rel = line.split("  ", 1)
        m += 1
        f = Path(root, rel)
        if not (f.is_file() and not f.is_symlink() and sha_file(f) == d):
            bad_n += 1
            bad(f"{label} evidence file altered or missing: {rel}")
    expect(sha_file(p) == pinned and m > 0 and bad_n == 0, f"{label} evidence: {m - bad_n} of {m} listed files unchanged (inventory pinned)")


CORRECTION_SUMS = "9b8e14792218ff963a88ff004de34448658a78caa3d9e73b5bc20bfaa305b229"  # docs/evidence/rlt-sdk-004b/correction-001/SHA256SUMS at d344343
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
    for name, ok_ in (("rlt-rv", lambda t: t == "rlt-rv 0.4.0"), ("rlt-sdk", lambda t: t.startswith(f"rlt-sdk {CANDIDATE_DIST[1]} "))):
        cp = subprocess.run([str(b / name), "--version"], capture_output=True, text=True, timeout=60)
        first = ((cp.stdout or cp.stderr).strip().splitlines() or [""])[0]
        expect(cp.returncode == 0 and ok_(first), f"{name} --version exit {cp.returncode}: {first[:60]}")
        REC.setdefault("versions", {})[name] = first
    cp = subprocess.run([str(b / "rlt-studio"), "--help"], capture_output=True, text=True, timeout=60)
    expect(cp.returncode == 0, f"rlt-studio --help exit {cp.returncode}")
    cp = subprocess.run([str(b / "python"), "-I", "-c", "import rlt_studio; print(rlt_studio.__version__)"], capture_output=True, text=True)
    expect(cp.returncode == 0 and cp.stdout.strip() == CANDIDATE_DIST[2], f"rlt_studio.__version__ {cp.stdout.strip()}")
    cp = subprocess.run([str(b / "rlt-sdk"), "workspace", "reevaluate", "--help"], capture_output=True, text=True, timeout=60)
    expect(cp.returncode == 0 and "--policy" in cp.stdout, f"rlt-sdk workspace reevaluate --help exit {cp.returncode}")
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
    rec = out / "records" / "C0-IDENTITY.json"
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
    for key, name in (("baseline", "C0-BASELINE-INSTALL"), ("candidate", "C6-OFFLINE-INSTALL")):
        p = out / "records" / f"{name}.json"
        if expect(p.is_file(), f"{name} record"):
            d = strict(p).get("distributions")
            expect(isinstance(d, dict) and len(d) == 3, f"{key} distributions recorded ({d})")
            ids.setdefault("distributions", {})[key] = d
    p = out / "records" / "C6-WHEELS.json"
    if expect(p.is_file(), "wheel record"):
        w = strict(p).get("wheels") or {}
        expect(len(w) == 3, f"three wheel digests ({sorted(w)})")
        ids["wheels"] = w
    stages = _stage_status(out)
    ids["backends"] = {"stage": stages.get("C6-BACKENDS-PRESENT")}
    if stages.get("C6-BACKENDS-PRESENT") == "PASS":
        for name, path in (("oxilean_verify", a.oxilean), ("oxilean_provenance", a.oxilean_provenance),
                           ("nanoda_pinned", a.nanoda_pinned), ("nanoda_patched", a.nanoda_patched)):
            if expect(bool(path) and Path(path).is_file(), f"backend {name} present"):
                ids["backends"][name] = {"path": path, "sha256": sha_file(path)}
        for name, path in (("nanoda_pinned", a.nanoda_pinned), ("nanoda_patched", a.nanoda_patched)):
            prov = Path(path or "/nonexistent").parent / "nanoda-provenance.json"
            if expect(prov.is_file(), f"{name} provenance present"):
                ids["backends"][name]["provenance_sha256"] = sha_file(prov)
    ids["browser"] = {"stage": stages.get("C6-BROWSER")}
    if stages.get("C6-BROWSER") == "PASS":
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


def c_policies(a):
    """The shipped built-in policies are the registered bytes, and the installed candidate pins the same digests."""
    root = Path(a.root)
    reg, ship = root / "docs/evidence/rlt-sdk-004c/registered/policies", root / "sdk/src/rlt_sdk/workspace/policies"
    names = sorted(p.name for p in reg.iterdir())
    expect(names == sorted(REGISTERED_POLICIES) and sorted(p.name for p in ship.iterdir()) == names, f"registered and shipped policy sets ({names})")
    for n, digest in REGISTERED_POLICIES.items():
        expect(sha_file(reg / n) == digest and sha_file(ship / n) == digest, f"{n}: registered and shipped bytes have SHA-256 {digest[:16]}…")
    code = "import json; from rlt_sdk.workspace import semantic as s; print(json.dumps({k + '.json': v for k, v in s.BUILTIN.items()}))"
    cp = subprocess.run([a.python, "-I", "-c", code], capture_output=True, text=True, cwd="/")
    pinned = json.loads(cp.stdout) if cp.returncode == 0 else None
    expect(pinned == REGISTERED_POLICIES, "the installed candidate pins exactly the registered digests")
    REC["status"] = "PASS" if not F else "FAIL"


def c_b1b5(a):
    """The SDK-004B controls B1-B5, unchanged, run against the 004C candidate: every one as registered for the 004B candidate."""
    producers_ok(a)
    d = strict(a.results)
    roster = strict(a.roster)
    reg = {c["id"]: c for c in roster["controls"] if c["gate"] in ("B1", "B2", "B3", "B4", "B5")}
    expect(d.get("target") == "candidate" and d.get("roster_sha256") == sha_file(a.roster), "results of the 004B harness for the candidate expectations")
    expect(not d.get("roster_mismatch") and sorted(c["id"] for c in d["controls"]) == sorted(reg), f"all {len(reg)} B1-B5 controls recorded")
    for c in d["controls"]:
        want = reg[c["id"]]["expected"]["candidate"]
        if want == "N/A":
            expect(c["result"] == "NOT_APPLICABLE", f"{c['id']}: not applicable")
        else:
            expect(c["result"] == "PASS" and c.get("token") == want, f"{c['id']}: token {c.get('token')} == {want}")
    REC["summary"] = d.get("summary")
    REC["status"] = "PASS" if not F else "FAIL"


def c_mutants(a):
    producers_ok(a)
    d = strict(a.results)
    reg = {m["id"]: m for m in strict(a.roster)["mutants"]}
    expect(d.get("format") == "rlt-sdk-004c/mutants/1" and not d.get("roster_mismatch"), "mutation results for the registered roster")
    expect(d.get("reference", {}).get("passed") is True, "the unmutated candidate passes every control the mutants target")
    got = {m["id"]: m for m in d.get("mutants", [])}
    expect(sorted(got) == sorted(reg), f"every registered mutant run ({sorted(got)})")
    for i, m in reg.items():
        x = got.get(i, {})
        expect(x.get("result") == "DETECTED" and x.get("must_fail") == m["must_fail"] and not x.get("survived"),
               f"{i}: {x.get('result')} by {m['must_fail']}")
    REC["status"] = "ALL_DETECTED" if not F else "SURVIVED"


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
    # identities.json exists once C7-IDENTITIES ran; a run without that stage is INCOMPLETE through the summary
    required = {"stages.tsv", "summary.json"} | {f"records/{s}.json" for s in again.get("stages", {})}
    if "C7-IDENTITIES" in again.get("stages", {}):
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
    "C0-IDENTITY": ("identity", ("PASS",)),
    "C0-INVENTORIES": ("inventories", ("PASS",)),
    "C0-KERNELS": ("kernels", ("PASS",)),
    "C0-BASELINE-INSTALL": ("installed", ("PASS",)),
    "C0-BASELINE-PROBES": ("probes", ("REFERENCE_CLASSES",)),
    "C0-BASELINE-CONTROLS": ("controls", ("PASS",)),
    "C0-REGISTERED-POLICIES": ("policies", ("PASS",)),
    "C6-CHANGED-FILES": ("changed-files", ("MATCHES_REGISTERED",)),
    "C4-UNCHANGED": ("unchanged", ("UNCHANGED",)),
    "C6-WHEELS": ("wheels", ("PASS",)),
    "C6-OFFLINE-INSTALL": ("offline-install", ("PASS",)),
    "C6-CLI": ("cli", ("PASS",)),
    "C1-C4-CANDIDATE-CONTROLS": ("controls", ("PASS",)),
    "C2-ORIGINAL-PROBES": ("probes", ("REFERENCE_CLASSES",)),
    "C3-VERSIONED-PROBES": ("versioned", ("AS_REGISTERED",)),
    "C4-REPLAY": ("replay", ("PASS",)),
    "C4-LEGACY-WORKSPACES": ("workspaces", ("RECOMPUTE_IDENTICAL",)),
    "C4-LEGACY-CLI": ("legacy", ("IDENTICAL",)),
    "C4-INTERFACES": ("interfaces", ("SUPERSET",)),
    "C4-B1-B5": ("b1b5", ("PASS",)),
    "C5-MUTANTS": ("mutants", ("ALL_DETECTED",)),
    "C6-RLTRV-SUITE": ("suite", ("PASS",)),
    "C6-SDK-SUITE": ("suite", ("PASS",)),
    "C6-STUDIO-SUITES": ("suite", ("PASS",)),
    "C6-BACKENDS-ABSENT": ("discovery", ("PASS",)),
    "C6-BACKENDS-PRESENT": ("present", ("PASS",)),
    "C6-BROWSER": ("suite", ("PASS",)),
    "C7-IDENTITIES": ("identities", ("COMPLETE",)),
}
STAGES = tuple(STAGE_CHECKS)
OPTIONAL = ("C6-BROWSER", "C6-BACKENDS-PRESENT")  # registered PASS_OR_UNAVAILABLE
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
    s.add_argument("--baseline-results")
    s = sp.add_parser("policies"); s.add_argument("root"); s.add_argument("--python", required=True)
    s = sp.add_parser("b1b5"); s.add_argument("results"); s.add_argument("roster")
    s = sp.add_parser("mutants"); s.add_argument("results"); s.add_argument("roster")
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
