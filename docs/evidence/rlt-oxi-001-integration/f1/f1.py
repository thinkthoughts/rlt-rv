"""RLT-OXI-001-F1 experiments on the pinned, uncorrected OxiLean.

    python3 -I f1.py investigate --out FILE     hypotheses H1 to H4 (registration 001)
    python3 -I f1.py criteria --out FILE        correction criteria and negative controls (registration 002)

RLT_SDK_OXILEAN_VERIFY and RLT_SDK_OXILEAN_PROVENANCE name the backend; it must pass the accepted identity check.
Output is deterministic: verdicts and fuel levels only.
"""
import argparse
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path[:0] = [str(HERE), str(ROOT / "src"), str(ROOT / "sdk/src")]
sys.dont_write_bytecode = True
from rlt_rv.backends import lean_export, oxilean  # noqa: E402
from rlt_sdk import lean_backends  # noqa: E402

FX, O3X = HERE / "fixtures", HERE.parent / "o3/fixtures/exports"
DEFAULT = 2**24
STD = ["propext", "Classical.choice", "Quot.sound"]
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def backend():
    st = lean_backends.oxilean_status(os.environ.get("RLT_SDK_OXILEAN_VERIFY", "/nonexistent"), os.environ.get("RLT_SDK_OXILEAN_PROVENANCE"))
    if not st.available:
        sys.exit("NOT RUN: " + st.detail)
    return st.executable


def replay(exe, path, fuel):
    """[(record, verdict, detail)] at one fuel level."""
    r = subprocess.run([exe, "--no-color", "--quiet", "--json", "-", "--json-full", "--decl-fuel", str(fuel), str(path)], capture_output=True)
    if r.returncode not in (0, 1):
        sys.exit(f"{path}: refused with exit {r.returncode}: {r.stderr.decode()[:300]}")  # never read as an empty result
    return dict(exit=r.returncode, decls=[(d["name"], d["verdict"], d["detail"] or "") for d in json.loads(r.stdout)["decls"]])


verdict = lambda run, name: next((v for n, v, _ in run["decls"] if n == name), None)
roots = lambda run: sorted(n for n, v, d in run["decls"] if v == "rejected" and not d.startswith("depends on rejected declaration"))
tally = lambda run: {k: sum(v == k for _, v, _ in run["decls"]) for k in ("verified", "unsupported", "rejected")}


def request(export, target, fuel):
    ox = lean_backends.OxiLean(os.environ["RLT_SDK_OXILEAN_VERIFY"], os.environ["RLT_SDK_OXILEAN_PROVENANCE"])
    digest = lean_export.read(export).statement_closure_sha256(target)[0]
    r = ox.verify(export, [target], statement_digests={target: digest}, permitted_axioms=STD, limits={"decl_fuel": str(fuel)})
    return dict(assessment=r.assessment, failed=r.failed, unresolved=r.unresolved)


def investigate(exe):
    out = {}
    # H1: two records, and the threshold
    low, high = 1, DEFAULT
    while high - low > 1:
        mid = (low + high) // 2
        low, high = (mid, high) if verdict(replay(exe, FX / "Min.ndjson", mid), "Eq") != "verified" else (low, mid)
    levels = sorted({2**k for k in range(25)} | {low - 1, low, high, high + 1})
    rows = {}
    for f in levels:
        r = replay(exe, FX / "Min.ndjson", f)
        rows[f] = {n: v + (f" ({d})" if d else "") for n, v, d in r["decls"]}
    same = all((v["Eq"].startswith("unsupported")) == v["Quot"].startswith("rejected") for v in rows.values())
    out["H1"] = dict(holds=same, least_fuel_verifying_Eq=high, at_threshold_minus_1=rows[low], at_threshold=rows[high],
                     levels_with_false_rejection=[f for f in levels if rows[f]["Quot"].startswith("rejected")])
    # X1, added after H1 to H4: the same missing `Eq`, met by a quotient record whose type does name it
    rows = {f: {n: v + (f" ({d})" if d else "") for n, v, d in replay(exe, FX / "LiftFirst.ndjson", f)["decls"]} for f in (1, high - 1, high, DEFAULT)}
    out["X1"] = dict(holds=all(rows[f]["Quot.lift"] == "unsupported (dependency on an unsupported declaration)" for f in (1, high - 1))
                     and rows[high]["Quot.lift"] == "verified", levels=rows)
    # H2: roots of false rejections over the sweep
    sweep, h2 = {}, True
    cases = {p.stem: p for p in (FX / "QuotMin.ndjson", FX / "Strings.ndjson", *(O3X / f"{n}.ndjson" for n in ("Chain", "ChainRedefined", "Axioms", "Exec", "VelvetC16")))}
    cases["simple_add.solution"] = ROOT / "sdk/src/rlt_sdk/demos/data/lean/simple_add.solution.ndjson"
    cases["RLT001"] = ROOT / "tests/data/correspondence/RLT001.ndjson"
    for name, p in cases.items():
        full = replay(exe, p, DEFAULT)
        assert tally(full)["verified"] == len(full["decls"]), f"{name} is outside the hypothesis: it does not verify fully"
        rec = {}
        for k in range(25):
            r = replay(exe, p, 2**k)
            if roots(r):
                rec[2**k] = dict(tally(r), roots=roots(r), Eq=verdict(r, "Eq"))
        found = sorted({x for v in rec.values() for x in v["roots"]})
        h2 &= set(found) <= {"Quot"}
        sweep[name] = dict(records=len(full["decls"]), has_Quot=verdict(full, "Quot") is not None, roots=found, levels={str(f): v for f, v in rec.items()})
    out["H2"] = dict(holds=h2, exports=sweep)
    # H3: the accepted adapter's assessment
    q = FX / "QuotMin.ndjson"
    a, b = request(q, "O3.q", 256), request(q, "O3.q", DEFAULT)
    out["H3"] = dict(holds=a["assessment"] == "PROOF_REJECTED" and b["assessment"] == "VERIFIED_PASS", fuel_256=a, default=b)
    # H4: default fuel on the accepted corpora
    corpus = json.loads((HERE.parent / "o2/corpus.json").read_text())["exports"]
    bad, eq, n = [], 0, 0
    for p in [ROOT / e["path"] for e in corpus] + sorted(O3X.glob("*.ndjson")):
        r = replay(exe, p, DEFAULT)
        n += 1
        eq += verdict(r, "Eq") is not None
        bad += [f"{p.name}:{x}" for x, v, d in r["decls"] if v == "unsupported" or (x == "Eq" and v != "verified")]
    out["H4"] = dict(holds=not bad, exports=n, exports_with_Eq=eq, exceptions=bad)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["investigate", "criteria"])
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    for line in (FX / "SHA256SUMS").read_text().splitlines():
        h, n = line.split("  ", 1)
        assert sha(FX / n) == h, f"fixture {n} differs"
    exe = backend()
    if a.cmd == "investigate":
        res = investigate(exe)
    else:
        import criteria
        res = criteria.run(exe)
    Path(a.out).write_text(json.dumps(res, indent=1, sort_keys=True, ensure_ascii=False) + "\n")
    print(json.dumps({k: v.get("holds", v.get("status")) for k, v in res.items()}))


if __name__ == "__main__":
    main()
