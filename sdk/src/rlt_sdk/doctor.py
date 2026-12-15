"""`rlt-sdk doctor`: diagnose an installation without network access.

Each check reports OK, WARN or FAIL with a remedy. Exit status: 0 when no check
FAILs, 1 otherwise. Comparative execution needs Linux user namespaces; when they
are unavailable the mathematical functions still work and the check says so.
"""

from __future__ import annotations

import json
import platform
import shutil
import sys
import tempfile
from pathlib import Path

from . import _pins, _process
from .discovery import MissingDependency, identify, locate, read_manifest, sdk_home


def run_checks(root=None, binary=None, *, verify_lib: bool = False) -> list[dict]:
    out: list[dict] = []

    def add(name, status, detail, remedy=None):
        out.append({"check": name, "status": status, "detail": detail, **({"remedy": remedy} if remedy else {})})

    # platform
    plat = f"{platform.system()} {platform.machine()}; Python {platform.python_version()}"
    if sys.platform.startswith("linux") and platform.machine() in ("x86_64", "AMD64"):
        add("platform", "OK", plat + " (supported: Linux x86_64, Python >= 3.10)")
    else:
        add("platform", "WARN", plat + " is not a tested platform (supported: Linux x86_64)",
            "results may still be correct; comparative execution is unsupported here")
    if sys.version_info < (3, 10):
        add("python", "FAIL", f"Python {platform.python_version()}", "use Python >= 3.10")

    # packages
    try:
        import rlt_rv
        st = "OK" if rlt_rv.__version__ == _pins.RLT_RV_VERSION else "WARN"
        add("rlt-rv", st, f"rlt-rv {rlt_rv.__version__} (tested with {_pins.RLT_RV_VERSION})")
        try:
            from rlt_rv.correspondence import RESULT_FORMAT, schema
            ok = RESULT_FORMAT == _pins.CORRESPONDENCE_FORMAT and schema()["title"] == RESULT_FORMAT
            why = f"{RESULT_FORMAT}, schema present"
        except (ImportError, OSError, ValueError) as exc:
            ok, why = False, f"this rlt-rv lacks it ({type(exc).__name__})"
        add("correspondence", "OK" if ok else "FAIL", why,
            None if ok else "install rlt-rv and rlt-sdk from the same checkout (sdk/scripts/install.sh)")
    except ImportError:
        add("rlt-rv", "FAIL", "rlt-rv is not importable", "install rlt-rv from the same checkout (sdk/scripts/install.sh)")

    # manifest
    m = read_manifest()
    add("install manifest", "OK" if m else "WARN",
        f"{sdk_home() / 'install.json'}" + ("" if m else " not found"),
        None if m else "fine for development checkouts (RLT_SDK_RLT_ROOT); installer writes it")

    # RLT executable and identity
    try:
        r, b, man = locate(root, binary)
    except MissingDependency as exc:
        add("rlt executable", "FAIL", str(exc))
        return out
    ident = identify(r, b, man)
    add("rlt executable", "OK", f"{b} (sha256 {ident.binary_sha256})")
    add("rlt identity", "OK" if ident.pinned else "FAIL",
        f"commit {ident.commit} via {ident.commit_source}; tracked files clean: {ident.tracked_files_clean}"
        + ("" if ident.pinned else "; " + "; ".join(ident.problems)),
        None if ident.pinned else f"install RLT {_pins.RLT_COMMIT} with sdk/scripts/install.sh, or use strict=False knowingly")

    # rlt audit interface and an offline end-to-end proof
    cp = _process.run([str(b), "--root", str(r), "audit", "--schema", "claim"], cwd=str(r), timeout=60)
    try:
        title = json.loads(cp.stdout).get("title")
    except ValueError:
        title = None
    add("rlt audit interface", "OK" if cp.returncode == 0 and title == _pins.CLAIM_FORMAT else "FAIL",
        f"schema {title!r}, exit {cp.returncode}", None if title == _pins.CLAIM_FORMAT else
        "this RLT build lacks `rlt audit` (RLT-AGENT-001); install the pinned commit")
    try:
        from .client import RLT
        res = RLT(r, b, strict=False, timeout=120).prove("30 = 2 × 3 × 5")
        add("offline proof", "OK" if res.verified else "FAIL",
            f"30 = 2 × 3 × 5 (NAT-DEC, PEANO-ARITH): {res.status}, discovery {res.discovery}, "
            f"digest {'verified' if res.digest_verified else 'NOT verified'}")
    except Exception as exc:  # report, never crash the doctor
        add("offline proof", "FAIL", f"{type(exc).__name__}: {exc}")

    if verify_lib:
        cp = _process.run([str(b), "--root", str(r), "deps", "--verify-lib"], cwd=str(r), timeout=3600)
        add("theorem library", "OK" if cp.returncode == 0 else "FAIL", f"rlt deps --verify-lib exit {cp.returncode}",
            None if cp.returncode == 0 else "materialize generated certificates: the installer does this "
            "(scripts/gen-rlt006.py, gen-rlt007s1.py, gen-rlt007s4.py --materialize-only)")

    # tools for comparative verification
    for tool in ("git", "unshare"):
        add(tool, "OK" if shutil.which(tool) else "WARN", shutil.which(tool) or "not found",
            None if shutil.which(tool) else f"{tool} is needed only for comparative verification (rlt.compare)")
    try:
        from rlt_rv.compare.sandbox import IsolationUnavailable, probe
        try:
            d = probe()
            add("isolation sandbox", "OK", f"{d['backend']}: namespaces {', '.join(d['namespaces'])}; "
                f"inherited mounts {d.get('inherited_mounts', '?')}; network {d['network']}")
        except IsolationUnavailable as exc:
            add("isolation sandbox", "WARN", str(exc), "comparative execution is disabled; proofs and audits still work")
    except ImportError as exc:
        add("isolation sandbox", "FAIL", f"cannot import rlt_rv.compare: {exc}")

    # writable discovery area
    try:
        d = r / "target" / "rlt-audit"
        d.mkdir(parents=True, exist_ok=True)
        tempfile.TemporaryFile(dir=d).close()
        add("discovery output", "OK", f"{d} is writable")
    except OSError as exc:
        add("discovery output", "FAIL", f"{exc}", "rlt audit writes discovered certificates under <root>/target/rlt-audit")
    return out


def optional_checks() -> list[dict]:
    """Optional components (RLT-OXI-001). Their absence never fails the doctor."""
    try:
        from .lean_backends import nanoda_status, oxilean_status
        o, n = oxilean_status(), nanoda_status()
    except Exception as exc:  # report, never crash the doctor
        return [{"check": "lean backend", "status": "WARN", "detail": f"optional; status unavailable: {exc}"}]
    return [{"check": "lean backend", "status": "OK",
             "detail": ("OxiLean available: " if o.available else "optional OxiLean backend not installed: ") + o.detail},
            {"check": "lean compare", "status": "OK",
             "detail": ("Nanoda available: " + n.detail if n.available else
                        "optional Nanoda comparison engine not installed" if n.executable is None else
                        "Nanoda not used: " + n.detail)}]


def main(args) -> int:
    rows = run_checks(args.rlt_root, args.rlt_bin, verify_lib=args.verify_lib) + optional_checks()
    if args.json:
        print(json.dumps({"format": "rlt-sdk/doctor/1", "sdk": _pins.SDK_VERSION, "checks": rows}, indent=2,
                         ensure_ascii=False))
    else:
        print(f"rlt-sdk {_pins.SDK_VERSION} doctor (RLT pin {_pins.RLT_COMMIT})")
        for c in rows:
            print(f"  {c['status']:<4} {c['check']:<20} {c['detail']}")
            if c.get("remedy"):
                print(f"       {'':<20} -> {c['remedy']}")
    fails = [c for c in rows if c["status"] == "FAIL"]
    if not args.json:
        print("doctor: " + ("FAIL" if fails else "OK") + f" ({len(fails)} failing, "
              f"{sum(c['status'] == 'WARN' for c in rows)} warning)")
    return 1 if fails else 0
