#!/usr/bin/env python3
"""Stage the inputs of the rlt-semantics verification workspace.

Usage: make_inputs.py STAGE_DIR

Writes STAGE_DIR/requirements.json, STAGE_DIR/checks.json and copies the proof
artifacts from formal/rlt/. Every theorem becomes a mandatory *semantic*
requirement established by the `rlt` engine against its registered statement
(from formal/rlt/kernel-check.json) at the pinned RLT commit; the formal
manifest becomes a mandatory *integrity* requirement with a corresponding
sha256 check.
"""
import hashlib
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FORMAL = HERE.parent.parent / "formal" / "rlt"


def main(stage: str) -> None:
    out = Path(stage)
    out.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((FORMAL / "manifest.json").read_text(encoding="utf-8"))
    kc = json.loads((FORMAL / "kernel-check.json").read_text(encoding="utf-8"))
    reqs, checks, assets = [], {}, []
    for th in manifest["theorems"]:
        shutil.copy(FORMAL / th["file"], out / th["file"])
        assets.append(th["file"])
        reqs.append({"id": th["id"], "title": th["title"], "mandatory": True, "verification": "semantic"})
        checks[th["id"]] = [{
            "engine": "rlt",
            "label": f"RLT kernel, {th['table']} table",
            "proof": f"requirements/assets/{th['file']}",
            "proof_sha256": th["sha256"],
            "statement": kc["results"][th["id"]]["statement"],
            "kernel": {"commit": kc["rlt_commit"]},
        }]
    shutil.copy(FORMAL / "manifest.json", out / "manifest.json")
    assets.append("manifest.json")
    digest = hashlib.sha256((FORMAL / "manifest.json").read_bytes()).hexdigest()
    reqs.append({"id": "RV-FORMAL-MANIFEST", "title": "the formal manifest (tables, codes, theorem files) is the committed one",
                 "mandatory": True, "verification": "integrity", "artifacts": ["requirements/assets/manifest.json"]})
    checks["RV-FORMAL-MANIFEST"] = [{"engine": "sha256", "file": "requirements/assets/manifest.json", "expect": digest}]
    (out / "requirements.json").write_text(json.dumps({"schema": "rlt-rv/requirements/v1", "requirements": reqs}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (out / "checks.json").write_text(json.dumps({"schema": "rlt-rv/checks/v1", "checks": checks, "assets": sorted(assets)}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1])
