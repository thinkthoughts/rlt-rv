"""Builds frozen/policy.json from fixture bytes. Developer use, before the pre-execution manifest."""

from __future__ import annotations

from pathlib import Path

from . import gates
from .base import load, sha


def policy(example: Path, lean_dir: Path, target: str) -> dict:
    challenge = f"example : {target} := cpfsGoal\n"
    fixtures = {}
    for p in sorted(lean_dir.glob("L-*.lean")):
        b = p.read_bytes()
        lines = b.decode("utf-8").split("\n")
        assert lines[-1] == "" and b"\r" not in b
        fixtures[p.stem] = {
            "sha256": sha(b), "challenge_sha256": sha(b + challenge.encode()), "declaration": "cpfsGoal",
            "target_line": 1 + next(i for i, x in enumerate(lines) if x.startswith("theorem cpfsGoal ")),
            "print_line": 1 + lines.index("#print axioms cpfsGoal"), "challenge_line": len(lines)}
    return {
        "schema": "rlt-cpfs/policy/v1",
        "components": gates.components(load(example / "experiment.json")),
        "allowed_paths": ["wheel30.py"],
        "compare_argv": ["{python}", "-m", "rlt_rv", "compare", "run", "{experiment}", "--out", "{out}", "--allow-exec", "--rlt-root", "{rlt_root}"],
        "patch_identity": "SHA-256 of canonical {baseline_tree, changes}; changes = sorted [path, mode before, blob before, mode after, blob after] "
                          "against the baseline, renames as deletion plus addition. Exact identity only, no semantic equivalence.",
        "evidence_binding": "A claimed case output counts only if the file exists, its digest equals the claim, its own attempt, case and side equal the "
                            "claim, that digest is in this run's index for the same attempt, case and side, and its subject tree and registry components "
                            "are those under judgement. The claim's own verdict is never read.",
        "canonical": {"encoding": "UTF-8 sorted-key compact JSON + LF", "fields": ["id", "verdict", "dispositions", "reasons", "outcomes"],
                      "excluded": "host identities, timings, paths, attempt logs and raw outputs, all preserved beside the matrix"},
        "lean": {"target": target, "challenge": challenge, "argv": ["{lean}", "--json", "{file}"], "authorized_axioms": [],
                 "nonexistent_binary": "/nonexistent/rlt-cpfs-001a/lean", "fixtures": fixtures,
                 "accept": "exit 0, empty stderr, every stdout line strict JSON, no warning or error, exactly one axiom report for cpfsGoal at its registered line",
                 "reject": "exit 1 with at least one error and every error on the cpfsGoal line",
                 "challenge_fail": "exit 1 with at least one error, every error on the appended challenge line, axiom report unchanged",
                 "otherwise": "AMBIGUOUS: refused, never accepted"},
    }
