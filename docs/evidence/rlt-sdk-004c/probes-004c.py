"""RLT-SDK-004C versioned probes, mapped to the 004A audit probes they extend.

    PYTHON -I probes-004c.py --out RESULTS.json [--sdk-src DIR]

The original probes (docs/evidence/rlt-sdk-004a/probes/probes.py) stay untouched and keep testing format 1, whose
historical rules SDK-004C keeps: P-018, P-021, P-022 and P-023 therefore stay DEFECT_REPRODUCED on the candidate.
These probes repeat the same scenarios under the new contract (registration/2, registered comparison policies).
On the baseline the contract does not exist, so they record UNSUPPORTED_OPTION; on the candidate, HANDLED.

    P-018/004C-1 -> P-018  a later ERROR or TIMEOUT after COMPLETED: UNRESOLVED (exit 3), current attempt and retained observation shown
    P-021/004C-1 -> P-021  developer true, reviewer 1: never REPRODUCED under a typed policy (INVALID) or an untyped one (DIFFERS)
    P-022/004C-1 -> P-022  missing against the text (absent): DIFFERS, not REPRODUCED
    P-023/004C-1 -> P-023  the nested expectation false for an int is refused at registration; with 0 the obligation is SATISFIED
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import tempfile
from pathlib import Path


class Unsupported(Exception):
    pass


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def canonical(doc) -> bytes:
    return json.dumps(doc, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def contract():
    try:
        from rlt_sdk.workspace import model, semantic
        from rlt_sdk.workspace.package import REPLAY_STATUS
    except ImportError as exc:
        raise Unsupported(str(exc)) from None
    if not hasattr(model, "REGISTRATION_2"):
        raise Unsupported("no registration/2")
    return semantic, REPLAY_STATUS


def registration(tmp: Path, fields=None, checksums=False) -> dict:
    from rlt_rv.outcomes import load_spec
    from rlt_sdk import _pins
    from rlt_sdk.workspace import semantic
    spec = load_spec().identity()
    files = [("A", b"alpha\n")]
    arts, obs = [], []
    if checksums:
        files = [("DATA", b"alpha\n"), ("SUMS", f"{sha(b'alpha' + bytes([10]))}  DATA.txt\n".encode())]
    for i, data in files:
        p = tmp / "mat" / f"inputs/data/{i}.txt"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
        arts.append({"id": i, "role": "checksum-list" if i == "SUMS" else "other", "path": f"inputs/data/{i}.txt", "sha256": sha(data),
                     "bytes": len(data), "required": True})
    spec_ = {"artifacts": ["DATA"], "checksums": "SUMS"} if checksums else {"artifacts": ["A"]}
    obs.append({"id": "OB-A", "workflow": "RLT-OP-005", "role": "claim", "required": True, "question": "Are the registered bytes intact?",
                "spec": spec_, "expect": {"native": "INVENTORY_COMPLETE", **({"fields": fields} if fields else {})}})
    ref = {"id": "rlt-sdk.stable.op-005", "version": "1.0.0", "sha256": semantic.BUILTIN["rlt-sdk.stable.op-005@1.0.0"]}
    return {"format": "rlt-ws/registration/2", "id": "WS-PROBE-004C", "title": "Synthetic inventory", "question": "Are the synthetic artifacts intact?",
            "parent": None, "pins": {"rlt_commit": _pins.RLT_COMMIT, "outcome_spec": {"version": spec["version"], "sha256": spec["sha256"]}},
            "budget": {"obligation_timeout_seconds": 60, "max_artifact_bytes": 1 << 20}, "artifacts": arts, "obligations": obs, "policies": [ref]}


def p018(tmp: Path):
    contract()
    from rlt_sdk.workspace import Workspace, ops
    ws = Workspace.register(registration(tmp), tmp / "ws")
    ws.acquire(tmp / "mat")
    ws.execute(allow_exec=True)
    first = ws.reconcile()
    out = {"after_run_0001": {"status": first["obligations"][0]["test_obligation"]["status"], "exit": first["overall"]["exit"]}}
    for label, status in (("ERROR", ops.ERROR), ("TIMEOUT", ops.TIMEOUT)):
        original = ops._inventory
        ops._inventory = lambda ob, at, states, _s=status: ops.Attempt(_s, f"injected {_s} (probe fault injection)")
        try:
            ws.execute(allow_exec=True)
        finally:
            ops._inventory = original
        d = ws.reconcile()
        r = d["obligations"][0]
        out[f"after_{label}"] = {"test_obligation": r["test_obligation"], "exit": d["overall"]["exit"], "current_attempt": r["current_attempt"],
                                 "last_definite": r["last_definite"]}
    last = out["after_TIMEOUT"]
    ok = (last["test_obligation"]["status"], last["test_obligation"]["class"], last["exit"], last["current_attempt"]["execution"],
          last["last_definite"]["run"]) == ("UNRESOLVED", "CURRENT_ATTEMPT_UNSUCCESSFUL", 3, "TIMEOUT", "run-0001") \
        and out["after_ERROR"]["exit"] == 3 and out["after_run_0001"] == {"status": "SATISFIED", "exit": 0}
    return ("HANDLED" if ok else "DEFECT_REPRODUCED"), out


POLICY = {"format": "rlt-sdk/comparison-policy/1", "id": "probe-stable", "version": "1.0.0", "applies_to": {"document": "rlt-sdk/fixture/1"},
          "canonicalization": {"id": "rlt-sdk/json-canonical", "version": "1"}, "unknown_fields": "fail"}


def p021(tmp: Path):
    s, status = contract()
    dev = {"native": "INVENTORY_COMPLETE", "flag": True, "count": 0}
    rev = {"native": "INVENTORY_COMPLETE", "flag": 1, "count": False}
    typed = s.load_policy(canonical({**POLICY, "rules": [{"path": ["native"], "presence": "required", "type": {"kind": "string"}, "comparator": "exact"},
                                                         {"path": ["flag"], "presence": "required", "type": {"kind": "bool"}, "comparator": "exact"},
                                                         {"path": ["count"], "presence": "required", "type": {"kind": "int"}, "comparator": "exact"}]}))
    untyped = s.load_policy(canonical({**POLICY, "rules": [{"path": ["native"], "presence": "required", "type": {"kind": "string"}, "comparator": "exact"},
                                                           {"path": ["flag"], "presence": "required", "type": {"kind": "json"}, "comparator": "exact"},
                                                           {"path": ["count"], "presence": "required", "type": {"kind": "json"}, "comparator": "exact"}]}))
    rows = {}
    for name, p in (("typed", typed), ("untyped", untyped)):
        rec = s.compare(p, s.derived(dev, "developer"), s.derived(rev, "reviewer"))
        rows[name] = {"row": status[rec["verdict"]], "verdict": rec["verdict"], "canonical_identical": rec["identities"]["canonical_identical"]}
    ok = rows["typed"]["row"] == "INVALID" and rows["untyped"]["row"] == "DIFFERS"
    return ("HANDLED" if ok else "DEFECT_REPRODUCED"), rows


def p022(tmp: Path):
    s, status = contract()
    p = s.load_policy(canonical({**POLICY, "rules": [{"path": ["native"], "presence": "required", "type": {"kind": "string"}, "comparator": "exact"},
                                                     {"path": ["note"], "presence": "optional", "type": {"kind": "union", "of": [{"kind": "string"}, {"kind": "null"}]},
                                                      "comparator": "exact"}]}))
    out = {}
    for name, b in (("missing_vs_text_absent", {"native": "X", "note": "(absent)"}), ("missing_vs_null", {"native": "X", "note": None})):
        rec = s.compare(p, s.derived({"native": "X"}, "developer"), s.derived(b, "reviewer"))
        out[name] = {"row": status[rec["verdict"]], "findings": [(f["pointer"], f["status"]) for f in rec["findings"]]}
    ok = all(v["row"] == "DIFFERS" for v in out.values())
    return ("HANDLED" if ok else "DEFECT_REPRODUCED"), out


def p023(tmp: Path):
    contract()
    from rlt_sdk.workspace import Workspace, WorkspaceError
    out = {}
    for name, value in (("false_for_int", False), ("zero", 0)):
        t = tmp / name
        t.mkdir()
        reg = registration(t, {"checksums": {"status": "MATCH", "verified": ["DATA.txt"], "mismatch": [], "missing": [], "unparsed_lines": value}}, checksums=True)
        try:
            ws = Workspace.register(reg, t / "ws")
        except WorkspaceError as exc:
            out[name] = f"refused at registration: {exc.code}"
            continue
        ws.acquire(t / "mat")
        ws.execute(allow_exec=True)
        out[name] = ws.reconcile()["obligations"][0]["test_obligation"]["status"]
    ok = out == {"false_for_int": "refused at registration: INVALID_EXPECTATION", "zero": "SATISFIED"}
    return ("HANDLED" if ok else "DEFECT_REPRODUCED"), out


PROBES = [("P-018/004C-1", "P-018", "RV-DEV-010", p018), ("P-021/004C-1", "P-021", "RV-DEV-006", p021),
          ("P-022/004C-1", "P-022", "RV-DEV-006", p022), ("P-023/004C-1", "P-023", "RV-DEV-006", p023)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--sdk-src")
    a = ap.parse_args()
    if a.sdk_src:
        sys.path.insert(0, a.sdk_src)
    res = []
    for pid, maps, req, fn in PROBES:
        with tempfile.TemporaryDirectory() as td:
            try:
                outcome, obs = fn(Path(td))
            except Unsupported as exc:
                outcome, obs = "UNSUPPORTED_OPTION", str(exc)
            except Exception as exc:
                outcome, obs = "PROBE_ERROR", repr(exc)
        res.append({"id": pid, "maps_to": maps, "requirement": req, "outcome": outcome, "observed": obs})
        print(f"{pid} -> {maps}  {outcome}")
    Path(a.out).write_text(json.dumps({"format": "rlt-sdk-004c/versioned-probes/1", "probes": res}, indent=1, sort_keys=True, default=str) + "\n")
    return 1 if any(r["outcome"] == "PROBE_ERROR" for r in res) else 0


if __name__ == "__main__":
    sys.exit(main())
