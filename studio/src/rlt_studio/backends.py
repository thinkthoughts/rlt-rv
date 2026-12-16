"""Optional Lean checkers: registered, identified, selected and only then used.

Five things are kept apart:

    discoverable   its name is on PATH, or an SDK variable names it. Reported, never used.
    registered     someone ran `rlt-studio backend register SLOT EXECUTABLE` for this root; its digest was recorded
    identified     the SDK's identity check accepts it: pinned source, build record, executable digest
    selected       a request names the slot and the SHA-256 it means
    authorized     the person consented to the plan that shows this selection

The SDK itself falls back from variables to PATH. Checkers therefore run in a worker process whose PATH is a directory
of links to the tools comparisons need (git, unshare), and whose SDK variables name exactly the selected executables.
"""

from __future__ import annotations

import json
import os
import shutil
from pathlib import Path

from rlt_sdk import _pins
from rlt_sdk.discovery import sha256_file
from rlt_sdk.workspace._io import pretty

from .store import Store, StudioError, now

NAMES = {"oxilean": "oxilean-verify", "nanoda": "rlt-oxi-nanoda-perdecl"}
SLOTS = {"oxilean": ("oxilean", None, "OxiLean"), "nanoda": ("nanoda", "pinned", "Nanoda, pinned upstream"),
         "nanoda-patched-candidate": ("nanoda", "patched-candidate", "Nanoda, patched candidate")}
VARIABLES = ("RLT_SDK_OXILEAN_VERIFY", "RLT_SDK_OXILEAN_PROVENANCE", "RLT_SDK_NANODA_PERDECL", "RLT_SDK_NANODA_PINNED", "RLT_SDK_NANODA_PATCHED")
TOOLS = ("git", "unshare")
FORMAT = "rlt-studio/backends/1"
_LAUNCH: dict = {}


def quiet_environment() -> None:
    """Move the SDK's backend variables out of this process; what they said is kept for the System view."""
    for v in VARIABLES:
        if v in os.environ:
            _LAUNCH[v] = os.environ.pop(v)


def _read(store: Store) -> dict:
    p = store.root / "backends.json"
    if p.is_symlink():
        raise StudioError(409, "SYMLINK", "backends.json is a symbolic link")
    if not p.exists():
        return {}
    doc = json.loads(p.read_text(encoding="utf-8"))
    if doc.get("format") != FORMAT or set(doc["backends"]) - set(SLOTS):
        raise StudioError(409, "BACKENDS_MALFORMED", f"{p} is not a backend registration of this version")
    return doc["backends"]


def _write(store: Store, b: dict) -> None:
    tmp = store.root / f".backends-{os.getpid()}"
    tmp.write_bytes(pretty({"format": FORMAT, "backends": b}))
    os.replace(tmp, store.root / "backends.json")


def check(slot: str, executable: str, provenance: str | None = None) -> dict:
    """The SDK's own identity checks, as one of ESTABLISHED, UNESTABLISHED or REFUSED. Runs no checker."""
    from rlt_sdk.lean_backends import nanoda_identity, nanoda_status, oxilean_status
    family, variant, _ = SLOTS[slot]
    if family == "oxilean":
        st = oxilean_status(executable, provenance)
        identity = "ESTABLISHED" if st.available else "UNESTABLISHED" if st.provenance is None else "REFUSED"
        record = {"source_commit": _pins.OXILEAN_SOURCE_COMMIT, "version": _pins.OXILEAN_VERSION} if st.available else None
        return {"identity": identity, "detail": st.detail, "provenance": st.provenance, "record": record}
    st = nanoda_status(executable, variant=variant)
    if not st.available:
        return {"identity": "REFUSED", "detail": st.detail, "provenance": st.provenance, "record": None}
    ident = nanoda_identity(executable)
    known = ident.variant == variant  # the SDK accepts a build without a record as "unidentified"; Studio leaves it unselectable
    return {"identity": "ESTABLISHED" if known else "UNESTABLISHED", "detail": st.detail, "provenance": ident.provenance,
            "record": ident.to_dict() if known else None}


def register(store: Store, slot: str, executable: str, provenance: str | None = None) -> dict:
    if slot not in SLOTS:
        raise StudioError(422, "UNKNOWN_BACKEND", f"backend: one of {', '.join(SLOTS)}")
    exe = Path(executable).expanduser().resolve()
    if not exe.is_file() or not os.access(exe, os.X_OK):
        raise StudioError(422, "BACKEND_MISSING", f"{exe} is not an executable file")
    prov = str(Path(provenance).expanduser().resolve()) if provenance else None
    c = check(slot, str(exe), prov)
    if c["identity"] == "REFUSED":
        raise StudioError(422, "BACKEND_IDENTITY", f"{slot}: {c['detail']}")
    b = _read(store)
    b[slot] = {"executable": str(exe), "sha256": sha256_file(exe), "provenance": prov, "registered_at": now()}
    _write(store, b)
    return {"slot": slot, **b[slot], **c}


def remove(store: Store, slot: str) -> None:
    b = _read(store)
    if slot not in b:
        raise StudioError(404, "NOT_FOUND", f"{slot} is not registered")
    del b[slot]
    _write(store, b)


def status(store: Store) -> dict:
    """Every slot as it is now. A registered file that changed is reported and cannot be selected."""
    reg, out = _read(store), {}
    for slot, (family, variant, label) in SLOTS.items():
        r = reg.get(slot)
        row = {"slot": slot, "label": label, "family": family, "registered": r is not None, "executable": None, "sha256": None,
               "identity": "NOT_REGISTERED", "selectable": False, "record": None,
               "detail": f"not registered; run: rlt-studio backend register {slot} EXECUTABLE"}
        if r:
            row.update(executable=r["executable"], sha256=r["sha256"], registered_at=r["registered_at"])
            p = Path(r["executable"])
            if not p.is_file():
                row.update(identity="MISSING", detail="the registered file is gone")
            elif sha256_file(p) != r["sha256"]:
                row.update(identity="CHANGED", detail="the file is no longer the one that was registered; register it again after checking it")
            else:
                c = check(slot, r["executable"], r["provenance"])
                row.update(identity=c["identity"], detail=c["detail"], record=c["record"], provenance=c["provenance"])
                row["selectable"] = c["identity"] == "ESTABLISHED"
        out[slot] = row
    return out


def ambient(store: Store) -> list[dict]:
    """What the SDK's discovery would find from this server's launch environment. Shown, never used."""
    reg = {r["executable"] for r in _read(store).values()}
    seen, out = set(), []
    for family, name in NAMES.items():
        var = VARIABLES[0] if family == "oxilean" else VARIABLES[2]
        for how, p in ((f"${var}", _LAUNCH.get(var)), ("PATH", shutil.which(name))):
            if not p or (how, p) in seen:
                continue
            seen.add((how, p))
            real = str(Path(p).resolve())
            ok = Path(real).is_file()
            c = check(family, real) if ok else {"identity": "MISSING", "detail": "no such file"}
            out.append({"family": family, "found_by": how, "path": p, "executable": real, "sha256": sha256_file(Path(real)) if ok else None,
                        "identity": c["identity"], "detail": c["detail"], "registered": real in reg, "used": False})
    return out


def select(store: Store, wanted) -> dict:
    """{slot: sha256} as requested -> {slot: registered entry}. Anything but an exact, identified match is refused."""
    if wanted is None:
        return {}
    if not isinstance(wanted, dict) or set(wanted) - set(SLOTS):
        raise StudioError(422, "UNKNOWN_BACKEND", f"backends: an object with keys among {', '.join(SLOTS)}")
    wanted = {k: v for k, v in wanted.items() if v is not None}
    if {"nanoda", "nanoda-patched-candidate"} <= set(wanted):
        raise StudioError(422, "BACKEND_CONFLICT", "the pinned and the patched Nanoda are separate selections; run them one after the other")
    now_, out = status(store), {}
    for slot, sha in wanted.items():
        s = now_[slot]
        if not s["registered"]:
            raise StudioError(409, "BACKEND_NOT_REGISTERED", f"{slot} is not registered with this Studio root")
        if s["sha256"] != sha:
            raise StudioError(409, "BACKEND_IDENTITY", f"{slot}: the registered executable has SHA-256 {s['sha256']}, the request names {sha}")
        if not s["selectable"]:
            raise StudioError(409, "BACKEND_IDENTITY", f"{slot}: identity {s['identity']}: {s['detail']}")
        out[slot] = {k: s[k] for k in ("slot", "label", "executable", "sha256", "identity", "provenance", "record")}
    return out


def link_tools(store: Store) -> None:
    """Once per server start: links to exactly the tools a comparison needs."""
    tools = store.root / "runtime" / "tools"
    tools.mkdir(exist_ok=True)
    for p in tools.iterdir():
        p.unlink()
    for t in TOOLS:
        if found := shutil.which(t):
            (tools / t).symlink_to(Path(found).resolve())


def environment(store: Store, chosen: dict) -> dict:
    """The complete environment of a worker: nothing is inherited except what is listed here."""
    tools = store.root / "runtime" / "tools"
    env = {"PATH": str(tools), "HOME": os.environ.get("HOME", "/"), "LC_ALL": "C.UTF-8", "LANG": "C.UTF-8", "PYTHONDONTWRITEBYTECODE": "1"}
    for v in ("RLT_SDK_HOME", "RLT_SDK_RLT_ROOT", "RLT_SDK_RLT_BIN", "PYTHONPATH", "TMPDIR"):  # which SDK and kernel: the launcher's explicit choice
        if os.environ.get(v):
            env[v] = os.environ[v]
    for slot, b in chosen.items():
        if SLOTS[slot][0] == "oxilean":
            env["RLT_SDK_OXILEAN_VERIFY"], env["RLT_SDK_OXILEAN_PROVENANCE"] = b["executable"], b["provenance"]
        else:
            env["RLT_SDK_NANODA_PERDECL"] = b["executable"]
    return env
