"""Verification workspace layout.

<workspace>/
  rlt-rv.json                       workspace config
  requirements/requirements.json    registered requirements
  requirements/checks.json          registered independent checks (+ assets/)
  submissions/<reviewer>/
      source/<archive name>         pinned copy of the imported archive (files only)
      files/...                     safely extracted contents
      submission.json               import record: hashes, adapter, parsed claims
  independent/results.json          independent engine results (written by reconcile)
  independent/logs/                 engine logs
  reports/                          reconciliation.json, matrix.{tsv,md}, assessment.{md,json}
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from .util import RvError, dump_json, load_json, sha256_file

CONFIG_NAME = "rlt-rv.json"
CONFIG_SCHEMA = "rlt-rv/workspace/v1"


@dataclass
class Workspace:
    root: Path
    config: dict
    # RLT-SDK-004B (B2): registries read once and pinned by an independently supplied digest. While set,
    # this object serves exactly those parsed bytes; the files on disk are not read again.
    pinned: dict = field(default_factory=dict, repr=False, compare=False)

    @property
    def requirements_file(self) -> Path:
        return self.root / "requirements" / "requirements.json"

    @property
    def checks_file(self) -> Path:
        return self.root / "requirements" / "checks.json"

    @property
    def assets_dir(self) -> Path:
        return self.root / "requirements" / "assets"

    @property
    def submissions_dir(self) -> Path:
        return self.root / "submissions"

    @property
    def independent_dir(self) -> Path:
        return self.root / "independent"

    @property
    def reports_dir(self) -> Path:
        return self.root / "reports"

    def submission_dir(self, reviewer: str) -> Path:
        return self.submissions_dir / reviewer

    # ------------------------------------------------------------------ factories

    @classmethod
    def init(cls, root: Path, title: str) -> "Workspace":
        root = root.resolve()
        cfg = root / CONFIG_NAME
        if cfg.exists():
            raise RvError(f"{root} is already an rlt-rv workspace")
        if root.exists() and any(root.iterdir()):
            raise RvError(f"{root} exists and is not empty")
        for d in ("requirements", "submissions", "independent", "reports"):
            (root / d).mkdir(parents=True, exist_ok=True)
        config = {"schema": CONFIG_SCHEMA, "title": title}
        dump_json(config, cfg)
        dump_json({"schema": "rlt-rv/requirements/v1", "requirements": []}, root / "requirements" / "requirements.json")
        return cls(root, config)

    @classmethod
    def open(cls, root: Path) -> "Workspace":
        root = root.resolve()
        cfg = root / CONFIG_NAME
        if not cfg.is_file():
            raise RvError(f"{root} is not an rlt-rv workspace (run 'rlt-rv init {root}')")
        config = load_json(cfg)
        if config.get("schema") != CONFIG_SCHEMA:
            raise RvError(f"{cfg}: unsupported schema {config.get('schema')!r}")
        return cls(root, config)

    # ------------------------------------------------------------------ accessors

    def requirements(self) -> list[dict]:
        if "requirements" in self.pinned:
            return self.pinned["requirements"]["doc"].get("requirements", [])
        if not self.requirements_file.is_file():
            return []
        return load_json(self.requirements_file).get("requirements", [])

    def checks(self) -> dict:
        if "checks" in self.pinned:
            return self.pinned["checks"]["doc"]
        if not self.checks_file.is_file():
            return {"schema": "rlt-rv/checks/v1", "checks": {}, "assets": {}}
        return load_json(self.checks_file)

    def registry_sha256(self, name: str) -> str | None:
        """SHA-256 of the requirements or checks registry: of the pinned bytes when pinned, else of the file."""
        if name in self.pinned:
            return self.pinned[name]["sha256"]
        p = self.requirements_file if name == "requirements" else self.checks_file
        if name == "requirements":
            return sha256_file(p)
        return sha256_file(p) if p.is_file() else None

    def reviewers(self) -> list[str]:
        if not self.submissions_dir.is_dir():
            return []
        return sorted(p.name for p in self.submissions_dir.iterdir() if (p / "submission.json").is_file())

    def submission(self, reviewer: str) -> dict:
        return load_json(self.submission_dir(reviewer) / "submission.json")

    def rel(self, p: Path) -> str:
        return p.resolve().relative_to(self.root).as_posix()
