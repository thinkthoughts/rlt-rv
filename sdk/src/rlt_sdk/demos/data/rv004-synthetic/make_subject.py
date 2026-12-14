"""Recreate the RLT-RV-004 synthetic subject repository deterministically.

    python3 make_subject.py OUT.bundle

Two commits with fixed authors and dates, so their ids are reproducible:
the baseline introduces `wheel30.spokes()` with an off-by-one range that drops
29; the candidate corrects the range. The ids printed must equal those pinned
in experiment.json. (Bundle bytes may differ between git versions; the
experiment pins the committed bundle's SHA-256 and the commit and tree ids.)
"""

import os
import subprocess
import sys
import tempfile
from pathlib import Path

BASELINE = '''"""wheel30: residues modulo 30 = 2 x 3 x 5 (synthetic RLT-RV-004 subject)."""

MODULUS = 30


def residue(n: int) -> int:
    """n modulo 30, for n >= 0."""
    if n < 0:
        raise ValueError("negative input")
    return n % MODULUS


def _coprime(r: int) -> bool:
    return r % 2 != 0 and r % 3 != 0 and r % 5 != 0


def spokes() -> list[int]:
    """The residues 0 < r < 30 coprime to 30 (the eight wheel-30 spokes)."""
    return [r for r in range(1, MODULUS - 1) if _coprime(r)]


def is_spoke(n: int) -> bool:
    """Whether n lies on a spoke, i.e. residue(n) is coprime to 30."""
    return residue(n) in spokes()
'''

CANDIDATE = BASELINE.replace("range(1, MODULUS - 1)", "range(1, MODULUS)")
README = "# wheel30\n\nSynthetic subject for RLT-RV-004 comparative verification.\n"


def git(repo, *args, env=None):
    subprocess.run(["git", "-C", str(repo), *args], check=True, env=env, capture_output=True)


def main(out: str) -> None:
    assert CANDIDATE != BASELINE
    base_env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    base_env.update({"GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
                     "GIT_AUTHOR_NAME": "RLT-RV-004 fixture", "GIT_AUTHOR_EMAIL": "fixture@rlt-rv.invalid",
                     "GIT_COMMITTER_NAME": "RLT-RV-004 fixture", "GIT_COMMITTER_EMAIL": "fixture@rlt-rv.invalid"})
    with tempfile.TemporaryDirectory() as td:
        repo = Path(td) / "wheel30"
        subprocess.run(["git", "init", "-q", "-b", "main", str(repo)], check=True, env=base_env)
        for msg, src, date in (("baseline: wheel30 spokes and residues", BASELINE, "2026-12-01T00:00:00Z"),
                               ("candidate: include residue 29 in spokes()", CANDIDATE, "2026-12-02T00:00:00Z")):
            (repo / "wheel30.py").write_text(src)
            (repo / "README.md").write_text(README)
            env = dict(base_env, GIT_AUTHOR_DATE=date, GIT_COMMITTER_DATE=date)
            git(repo, "add", "wheel30.py", "README.md", env=env)
            git(repo, "commit", "-q", "-m", msg, env=env)
        ids = subprocess.run(["git", "-C", str(repo), "log", "--format=%H %T %s"], check=True,
                             capture_output=True, text=True, env=base_env).stdout
        git(repo, "bundle", "create", str(Path(out).resolve()), "--all", env=base_env)
    print(ids, end="")


if __name__ == "__main__":
    main(sys.argv[1])
