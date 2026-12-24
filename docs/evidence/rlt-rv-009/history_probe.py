"""RLT-RV-009 probe: what the accepted RLT-RV keeps of an earlier failure. Changes nothing it reads.

    python -I history_probe.py --out FILE      (environment with the accepted RLT-RV at 5b8a95e)
"""
import argparse, json, subprocess, sys, tempfile
from pathlib import Path

BIN = Path(sys.executable).parent / "rlt-rv"


def run(ws, *a):
    return subprocess.run([BIN, *a] if ws is None else [BIN, "-w", ws, *a], capture_output=True, text=True, timeout=120)


def setup(t, code):
    ws = t / "ws"
    run(None, "init", str(ws), "--title", "probe")
    put(t, ws, code)
    return ws


def put(t, ws, code):
    (t / "r.json").write_text(json.dumps({"schema": "rlt-rv/requirements/v1", "requirements": [{"id": "R-1", "title": "probe"}]}))
    (t / "c.json").write_text(json.dumps({"schema": "rlt-rv/checks/v1", "checks": {"R-1": [{"engine": "command", "argv": ["{python}", "-c", code]}]}, "assets": []}))
    for k, f in (("requirements", "r.json"), ("checks", "c.json")):
        p = run(ws, "import", k, str(t / f), "--replace")
        if p.returncode:
            p = run(ws, "import", k, str(t / f))
        assert p.returncode == 0, p.stderr


def reconcile(ws):
    p = run(ws, "reconcile", "--allow-exec")
    d = json.loads((ws / "reports/reconciliation.json").read_text())
    return d["overall"]["status"]


def files(ws):
    return sorted(p.relative_to(ws).as_posix() for p in ws.rglob("*") if p.is_file())


TOKEN = "Q" * 7 + "-first-failure"  # printed by the failing run only; the command itself never contains it


def mentions(ws):
    return [f for f in files(ws) if TOKEN in (ws / f).read_text(errors="replace")]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    out, rows = ap.parse_args().out, {}
    with tempfile.TemporaryDirectory() as d:  # one registered check that fails once and passes afterwards
        t = Path(d)
        ws = setup(t, f"import sys,pathlib;p=pathlib.Path({str(t / 'seen')!r});e=p.exists();p.touch();print('Q'*7+'-first-failure' if not e else 'ok');sys.exit(0 if e else 1)")
        a, before = reconcile(ws), files(ws)
        kept_a = mentions(ws)
        b = reconcile(ws)
        rows["H1 same registration, run again"] = {"first": a, "second": b, "files that showed the failure": kept_a, "files that still show it": mentions(ws), "file list unchanged": before == files(ws)}
    with tempfile.TemporaryDirectory() as d:  # the check is replaced by a weaker one
        t = Path(d)
        ws = setup(t, "import sys;print('Q'*7+'-first-failure');sys.exit(1)")
        a = reconcile(ws)
        put(t, ws, "import sys;sys.exit(0)")
        b = reconcile(ws)
        rows["H2 registry replaced after a failure"] = {"first": a, "second": b, "files that still show the failure": mentions(ws), "copies of the first registry": [f for f in files(ws) if "sys.exit(1)" in (ws / f).read_text(errors="replace")]}
    Path(out).write_text(json.dumps(rows, indent=1) + "\n")
    print(json.dumps(rows, indent=1))


if __name__ == "__main__":
    main()
