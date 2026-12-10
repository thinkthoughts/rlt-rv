#!/usr/bin/env python3
"""Build byte-reproducible archives of the example inputs.

zip entries: sorted, stored (no compression), fixed 1980-01-01 timestamp, mode 0644.
tar entries: sorted, uncompressed, mtime 0, uid/gid 0, mode 0644.
Usage: make_archives.py OUTDIR
"""
import io
import sys
import tarfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent


def files_under(base: Path, top: str):
    root = base / top
    return sorted(p.relative_to(base).as_posix() for p in root.rglob("*") if p.is_file())


def make_zip(base: Path, top: str, out: Path) -> None:
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_STORED) as zf:
        for rel in files_under(base, top):
            info = zipfile.ZipInfo(rel, date_time=(1980, 1, 1, 0, 0, 0))
            info.external_attr = 0o100644 << 16
            info.create_system = 3
            zf.writestr(info, (base / rel).read_bytes())


def make_tar(base: Path, top: str, out: Path) -> None:
    with tarfile.open(out, "w", format=tarfile.USTAR_FORMAT) as tf:
        for rel in files_under(base, top):
            data = (base / rel).read_bytes()
            info = tarfile.TarInfo(rel)
            info.size, info.mtime, info.mode = len(data), 0, 0o644
            info.uid = info.gid = 0
            info.uname = info.gname = ""
            tf.addfile(info, io.BytesIO(data))


def main(outdir: str) -> None:
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    make_zip(HERE / "package", "B-REVIEWER-INPUT", out / "B-REVIEWER-INPUT.zip")
    make_zip(HERE / "reviewers" / "reviewer-a", "review", out / "reviewer-a-review.zip")
    make_tar(HERE / "reviewers" / "reviewer-b", "review", out / "reviewer-b-review.tar")


if __name__ == "__main__":
    main(sys.argv[1])
