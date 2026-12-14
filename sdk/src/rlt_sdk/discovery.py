"""Locating the RLT executable and establishing its identity.

Search order for the RLT checkout:
  1. the `root` argument;
  2. $RLT_SDK_RLT_ROOT;
  3. the install manifest install.json written by sdk/scripts/install.sh, in $RLT_SDK_HOME, else
     in the installation whose virtual environment runs this interpreter, else ~/.local/share/rlt-sdk.
The executable is `<root>/target/release/rlt` unless `binary` / $RLT_SDK_RLT_BIN names another.

Identity is reported, never assumed: the git commit of the checkout, whether its
tracked files are unmodified, the SHA-256 of the executable, and the values the
installer recorded. In strict mode (the default) any disagreement with the pin
raises IdentityError before RLT is run.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path

from . import _pins


class SDKError(Exception):
    """Base class for SDK errors."""


class MissingDependency(SDKError):
    """A required program or file is absent. The message says how to supply it."""


class IdentityError(SDKError):
    """The located software differs from the pinned identity."""


def sdk_home() -> Path:
    """$RLT_SDK_HOME; else the installation this interpreter belongs to (<prefix>/venv); else the default."""
    if os.environ.get("RLT_SDK_HOME"):
        return Path(os.environ["RLT_SDK_HOME"])
    here = Path(sys.prefix).resolve().parent
    if (here / "install.json").is_file():
        return here
    return Path.home() / ".local" / "share" / "rlt-sdk"


def read_manifest(home: Path | None = None) -> dict | None:
    p = (home or sdk_home()) / "install.json"
    try:
        doc = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return doc if isinstance(doc, dict) and doc.get("format") == _pins.INSTALL_FORMAT else None


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


@dataclass
class Identity:
    root: str
    binary: str
    binary_sha256: str
    commit: str | None
    commit_source: str                     # "git" | "install-manifest" | "unknown"
    tracked_files_clean: bool | None
    pinned_commit: str = _pins.RLT_COMMIT
    manifest_binary_sha256: str | None = None
    problems: list[str] = field(default_factory=list)

    @property
    def pinned(self) -> bool:
        return not self.problems

    def to_dict(self) -> dict:
        d = asdict(self)
        d["status"] = "PINNED" if self.pinned else "UNPINNED"
        return d


def _git(root: Path, *args: str) -> str | None:
    if shutil.which("git") is None or not (root / ".git").exists():
        return None
    try:
        cp = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return cp.stdout.strip() if cp.returncode == 0 else None


def locate(root: str | os.PathLike | None = None, binary: str | os.PathLike | None = None) -> tuple[Path, Path, dict | None]:
    manifest = read_manifest()
    r = root or os.environ.get("RLT_SDK_RLT_ROOT") or (manifest or {}).get("rlt", {}).get("root")
    if not r:
        raise MissingDependency(
            "RLT is not installed for this user. Install it with sdk/scripts/install.sh from the rlt-rv "
            "checkout, or point the SDK at a built RLT checkout: RLT(root=PATH) or RLT_SDK_RLT_ROOT=PATH. "
            "Run `rlt-sdk doctor` for a full diagnosis.")
    rp = Path(r).expanduser().resolve()
    if not (rp / "kernel").is_dir() or not (rp / "spec" / "axioms.yaml").is_file():
        raise MissingDependency(f"{rp} is not an RLT checkout (no kernel/ or spec/axioms.yaml)")
    b = binary or os.environ.get("RLT_SDK_RLT_BIN")
    if not b and manifest and Path(manifest.get("rlt", {}).get("root", "")).expanduser().resolve() == rp:
        b = manifest["rlt"].get("binary")
    bp = Path(b).expanduser().resolve() if b else rp / "target" / "release" / "rlt"
    if not bp.is_file() or not os.access(bp, os.X_OK):
        raise MissingDependency(
            f"RLT executable not found at {bp}. Build it in {rp} with "
            f"`cargo build --release --locked` (Rust toolchain {_pins.RLT_TOOLCHAIN}), or re-run the installer.")
    use_manifest = manifest if manifest and Path(manifest["rlt"].get("root", "")).expanduser().resolve() == rp else None
    return rp, bp, use_manifest


def identify(root: Path, binary: Path, manifest: dict | None) -> Identity:
    commit = _git(root, "rev-parse", "HEAD")
    source = "git" if commit else "unknown"
    if commit is None and manifest:
        commit, source = manifest["rlt"].get("commit"), "install-manifest"
    status = _git(root, "status", "--porcelain", "--untracked-files=no")
    clean = (status == "") if status is not None else None
    ident = Identity(str(root), str(binary), sha256_file(binary), commit, source, clean,
                     manifest_binary_sha256=(manifest or {}).get("rlt", {}).get("binary_sha256"))
    if commit != _pins.RLT_COMMIT:
        ident.problems.append(f"RLT checkout is at {commit or 'an unknown commit'}; this SDK is pinned to {_pins.RLT_COMMIT}")
    if clean is False:
        ident.problems.append("RLT checkout has modified tracked files")
    if clean is None and source != "install-manifest":
        ident.problems.append("cannot determine whether RLT tracked files are unmodified (no git metadata)")
    if ident.manifest_binary_sha256 and ident.manifest_binary_sha256 != ident.binary_sha256:
        ident.problems.append("RLT executable differs from the one the installer built and recorded")
    return ident
