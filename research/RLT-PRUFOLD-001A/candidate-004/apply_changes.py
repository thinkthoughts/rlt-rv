#!/usr/bin/env python3
"""Apply Candidate 4's five source changes to a clean SP1 checkout: apply_changes.py SP1 HERE"""
import hashlib
import sys
from pathlib import Path


def git_blob(b):
    return hashlib.sha1(b"blob %d\0" % len(b) + b).hexdigest()


def edit(path, before, after, changes):
    b = path.read_bytes()
    assert git_blob(b) == before, f"{path}: unexpected original"
    for old, new in changes:
        assert b.count(old) == 1, f"{path}: anchor count"
        b = b.replace(old, new)
    assert git_blob(b) == after, f"{path}: unexpected result"
    path.write_bytes(b)


def copy(src, blob, dst):
    b = src.read_bytes()
    assert git_blob(b) == blob, f"{src}: unexpected content"
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(b)


sp1, here = Path(sys.argv[1]), Path(sys.argv[2])
script = sp1 / "examples/fibonacci/script"
# 1. Lock reconciliation, identical to Candidates 2 and 3.
old = (b'name = "slop-merkle-tree"\nversion = "6.10.0"\ndependencies = [\n'
       b' "itertools 0.14.0",\n "p3-merkle-tree",\n "serde",')
edit(sp1 / "examples/Cargo.lock", "fda31999ef0fbde28303d3a57cda2e63ba181df3",
     "a1bbfa4cc3fd985468d3d5d45de92fc56f31f69c", [(old, old.replace(b' "serde",', b' "rayon",\n "serde",'))])
# 2. Native-runner locking, identical to Candidate 3.
edit(sp1 / "crates/core/runner/build.rs", "762a0b1b2d2133dac65e2eadd37554f7ed6aae27",
     "e482799df46c54af75c2b7e5fc06c5f377da4fc6", [
         (b'let metadata = MetadataCommand::new().exec().expect("Failed to run cargo metadata");',
          b'let metadata = MetadataCommand::new().other_options(vec!["--locked".to_owned(), "--offline".to_owned()])'
          b'.exec().expect("Failed to run cargo metadata");'),
         (b'cmd.arg("build").arg("--manifest-path").arg(inner_manifest_path);',
          b'cmd.arg("build").arg("--locked").arg("--offline").arg("--manifest-path").arg(inner_manifest_path);')])
# 3-4. Existing sealed wrapper and guest-build adapter, unchanged.
copy(here.parent / "sp1_local_fib.rs", "1e9cd10df2e6de22381a82b4d3d131e31a5a939a", script / "src/bin/rlt_fib.rs")
copy(here.parent / "sp1_locked_build.rs", "5327f793d74f84a9081964b17eb0e76e8a0303a3", script / "build.rs")
# 5. New separate reader.
copy(here / "rlt_verify.rs", "aa66ba77be1b0d881839847daad0c4171a76f760", script / "src/bin/rlt_verify.rs")
