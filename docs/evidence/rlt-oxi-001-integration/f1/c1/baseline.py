"""Baseline of the unmodified OxiLean for C2, C3 and C4: python3 -I baseline.py. Needs RLT_SDK_OXILEAN_VERIFY. Prints JSON.
DupEq.ndjson is Min.ndjson with its `Eq` record written twice."""
import json, os, re, subprocess
from pathlib import Path
H = Path(__file__).resolve().parent
L = (H.parent / "fixtures/Min.ndjson").read_text().splitlines()
i = next(i for i, x in enumerate(L) if "inductive" in json.loads(x))
(H / "fixtures/DupEq.ndjson").write_text("\n".join(L[:i + 1] + L[i:]) + "\n")
out = {}
for name, path, fuel in [("C2", H / "fixtures/DupEq.ndjson", None), ("C3", H / "fixtures/DupEq.ndjson", 837), ("C4", H.parent / "fixtures/IllFormedEq.ndjson", None)]:
    a = [os.environ["RLT_SDK_OXILEAN_VERIFY"], "--no-color", *(["--decl-fuel", str(fuel)] if fuel else []), path.name]
    r = subprocess.run(a, capture_output=True, text=True, cwd=path.parent)
    assert r.returncode in (0, 1) and not r.stderr, r.stderr
    out[name] = {"file": path.name, "fuel": fuel or "default", "exit": r.returncode, "output": [re.sub(r"\s+[\d.]+ (?:ms|s|µs)$", "", x) for x in r.stdout.splitlines() if x.strip()]}
print(json.dumps(out, indent=1, ensure_ascii=False))
