#!/usr/bin/env python3
"""B5 and B6: the SDK pin check accepts the accepted SDK and refuses each altered one.

    python3 pin-controls.py WHEELS_DIR VENV_PYTHON OUT_FILE       works on copies in a temporary folder; both inputs are only read
"""
import json, shutil, subprocess, sys, tempfile, zipfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; wheels, python, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
T = Path(tempfile.mkdtemp(prefix="pin-")); rows = []
site = Path(subprocess.run([python, "-I", "-c", "import sysconfig;print(sysconfig.get_paths()['purelib'])"], capture_output=True, text=True, check=True).stdout.strip())
CORE = "rlt_sdk/workspace/core.py"


def run(name, accept, clue="", repo=None, wheels=None, python=None):
    r = subprocess.run([sys.executable, "-I", str(ROOT / "scripts/studio-sdk-pin.py"), "--repo", str(repo or T / "repo"), *(["--wheels", str(wheels)] if wheels else []), *(["--python", str(python)] if python else [])], capture_output=True, text=True)
    lines = [l for l in r.stdout.splitlines() if l.startswith("DIFFERENT")]
    good = (r.returncode == 0 and "SDK_PIN=ACCEPTED" in r.stdout) if accept else (r.returncode == 1 and any(clue in l for l in lines))
    rows.append({"case": name, "expected": "accepted" if accept else "refused", "result": "PASS" if good else "FAIL", "said": lines[:3] or r.stderr[-200:]}); print(rows[-1]["result"], name, lines[:1])


def clone(n):
    d = T / n; subprocess.run(["git", "clone", "-q", str(ROOT), str(d)], check=True); return d


def flip(p):
    b = bytearray(p.read_bytes()); b[len(b) // 2] ^= 1; p.write_bytes(bytes(b))


def wheel(n, change):
    d = T / n; shutil.copytree(wheels, d); f = next(d.glob("rlt_sdk-*.whl"))
    with zipfile.ZipFile(f) as z: items = [(i.filename, z.read(i)) for i in z.infolist()]
    with zipfile.ZipFile(f, "w") as z:
        for k, v in change(items): z.writestr(k, v)
    return d


def installed(n, change):
    """A stand-in interpreter that reports a copied site directory."""
    d = T / n; shutil.copytree(site, d / "site", ignore=shutil.ignore_patterns("pip", "__pycache__")); change(d / "site")
    e = d / "python"; e.write_text(f"#!/bin/sh\necho '{d / 'site'}'\n"); e.chmod(0o755); return e


clone("repo")
run("checkout, wheels and installation as accepted", True, wheels=wheels, python=python)
run("copied installation, unaltered", True, python=installed("i0", lambda s: None))
d = clone("r1"); flip(d / "sdk/src" / CORE); run("one byte in the checkout, uncommitted", False, "workspace/core.py is changed", repo=d)
d = clone("r2"); flip(d / "sdk/src" / CORE); subprocess.run(["git", "-C", d, "-c", "commit.gpgsign=false", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-qam", "x"], check=True); run("one byte in the checkout, committed", False, "sdk/: tree at HEAD", repo=d)
d = clone("r3"); (d / "sdk/src/rlt_sdk/extra.py").write_text("x = 1\n"); run("an added SDK file", False, "extra.py is added", repo=d)
d = clone("r4"); (d / "src/rlt_rv/outcome_report.py").unlink(); run("a missing RLT-RV file", False, "outcome_report.py is missing", repo=d)
for n, new in [("r5", '["rlt-sdk>=0.1.0.dev5"]'), ("r6", '["rlt-sdk==0.1.0.dev5", "requests"]')]:
    d = clone(n); p = d / "studio/pyproject.toml"; p.write_text(p.read_text().replace('["rlt-sdk==0.1.0.dev5"]', new)); run(f"Studio's dependency line: {new}", False, "dependency line", repo=d)
run("one byte in the wheel", False, "workspace/core.py is changed", wheels=wheel("w1", lambda i: [(k, v.replace(b"def ", b"dEf ", 1) if k == CORE else v) for k, v in i]))
run("an added file in the wheel", False, "extra.py is added", wheels=wheel("w2", lambda i: i + [("rlt_sdk/extra.py", b"")]))
run("a second package in the wheel", False, "outside the package", wheels=wheel("w3", lambda i: i + [("rlt_other/__init__.py", b"")]))
run("one byte in the installation", False, "workspace/core.py is changed", python=installed("i1", lambda s: flip(s / CORE)))
run("an added file in the installation", False, "extra.py is added", python=installed("i2", lambda s: (s / "rlt_sdk/extra.py").write_text("")))
run("a path file that would load another SDK", False, "other.pth", python=installed("i3", lambda s: (s / "other.pth").write_text("/tmp\n")))
run("the installed SDK replaced by a link", False, "installation rlt_sdk", python=installed("i4", lambda s: ((s / "rlt_sdk").rename(s.parent / "moved"), (s / "rlt_sdk").symlink_to(s.parent / "moved"))))
run("another installed version", False, "records", python=installed("i5", lambda s: next(s.glob("rlt_sdk-*.dist-info")).rename(s / "rlt_sdk-0.1.0.dev6.dist-info")))
shutil.rmtree(T); ok = all(r["result"] == "PASS" for r in rows)
out.write_text(json.dumps({"result": "PASS" if ok else "FAIL", "cases": rows}, indent=1).replace(str(T), "TMP") + "\n"); print(len(rows), "cases", "PIN_CONTROLS=" + ("PASS" if ok else "FAIL")); sys.exit(not ok)
