"""Import of reviewer submissions into a workspace."""

from __future__ import annotations

import hashlib
import shutil
from pathlib import Path, PurePosixPath

from . import adapters as ad
from .archive import Limits, detect_kind, extract
from .evidence import FileIndex, resolve_ref
from .integrity import check_list, coverage, manifest
from .util import RvError, canonical_json, check_id, dump_json, sha256_file
from .workspace import Workspace

SUBMISSION_SCHEMA = "rlt-rv/submission/v1"


def analyse(files_dir: Path, files: list[str], adapter: ad.Adapter) -> dict:
    """Parse the compliance table, resolve evidence and check embedded checksum lists."""
    hits = ad.find_compliance(adapter, files)
    if not hits:
        raise RvError(f"adapter {adapter.name!r}: no compliance table matching {adapter.compliance_globs}")
    if len(hits) > 1:
        raise RvError(f"adapter {adapter.name!r}: several compliance tables found: {hits}")
    comp = hits[0]
    root = str(PurePosixPath(comp).parent)
    root = "" if root == "." else root
    claims, findings, meta = ad.parse_compliance(adapter, files_dir / comp, comp)

    lists = [check_list(files_dir, lp, set(files)) for lp in ad.checksum_lists(adapter, files, root)]
    cov = coverage(lists)
    idx = FileIndex(files, root)
    for c in claims:
        res = []
        for ref in c["evidence_refs"]:
            r = resolve_ref(ref, idx, adapter)
            if r["kind"] == "file":
                r["sha256"] = sha256_file(files_dir / r["path"])
                r["integrity"] = cov.get(r["path"], "unlisted")
            elif r["kind"] == "directory":
                r["integrity"] = "n/a"
            res.append(r)
        c["evidence"] = res
    return {
        "compliance_file": comp,
        "root": root,
        "claims": claims,
        "parse_findings": findings,
        "table_meta": meta,
        "checksum_lists": lists,
        "checksum_coverage": cov,
    }


def import_submission(
    ws: Workspace,
    src: Path,
    reviewer: str,
    adapter_spec: str = "auto",
    expect_sha256: str | None = None,
    replace: bool = False,
    limits: Limits | None = None,
) -> dict:
    check_id(reviewer, "reviewer id")
    dest = ws.submission_dir(reviewer)
    if dest.exists() and not replace:
        raise RvError(f"submission {reviewer!r} already imported (use --replace)")
    kind = detect_kind(src)
    staging = ws.submissions_dir / f".staging-{reviewer}"
    if staging.exists():
        shutil.rmtree(staging)
    staging.mkdir(parents=True)
    try:
        if kind == "directory":
            archive_sha = None
        else:
            archive_sha = sha256_file(src)
            if expect_sha256 and archive_sha != expect_sha256.lower():
                raise RvError(f"{src.name}: sha256 {archive_sha} differs from expected {expect_sha256}")
            (staging / "source").mkdir()
            shutil.copyfile(src, staging / "source" / src.name)
            (staging / "source" / src.name).chmod(0o644)
        _, files = extract(src, staging / "files", limits)
        man = manifest(staging / "files", files)
        tree_sha = hashlib.sha256(canonical_json(man).encode()).hexdigest()
        if kind == "directory" and expect_sha256 and tree_sha != expect_sha256.lower():
            raise RvError(f"{src.name}: tree sha256 {tree_sha} differs from expected {expect_sha256}")
        adapter = ad.detect_adapter(files) if adapter_spec == "auto" else ad.load_adapter(adapter_spec)
        analysis = analyse(staging / "files", files, adapter)
        record = {
            "schema": SUBMISSION_SCHEMA,
            "reviewer": reviewer,
            "source": {
                "name": src.name,
                "kind": kind,
                "sha256": archive_sha,
                "pinned_sha256": expect_sha256.lower() if expect_sha256 else None,
                "copy": f"source/{src.name}" if archive_sha else None,
            },
            "tree_sha256": tree_sha,
            "adapter": adapter.to_dict(),
            "manifest": man,
            **analysis,
        }
        dump_json(record, staging / "submission.json")
        if dest.exists():
            shutil.rmtree(dest)
        staging.rename(dest)
        return record
    except BaseException:
        shutil.rmtree(staging, ignore_errors=True)
        raise
