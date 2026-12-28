"""Deterministic single-fault variants of the known correction, their exact diffs and derived registries.

    sh run.sh variants OUT_FIXTURES_DIR

Used once by the developer; the committed bundle, trees, diffs and registries are the frozen fixtures.
"""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

from .base import canonical, dump, git, load, sha, sha_file


def once(text: str, old: str, new: str) -> str:
    assert text.count(old) == 1, f"{old!r} occurs {text.count(old)} times"
    return text.replace(old, new)


def _is_spoke(src: str, body: str) -> str:
    head, sep, tail = src.partition("def is_spoke(n: int) -> bool:\n")
    assert sep and "\ndef " not in tail and tail.endswith("return residue(n) in spokes()\n")
    return head + sep + body


# control -> (title, edit of {path: text}); each edit starts from the correction, one fault each
EDITS = {
    "A03": ("correction plus one newline appended to README.md (outside the allowed scope)",
            lambda t: {**t, "README.md": t["README.md"] + "\n"}),
    "A07": ("correction with is_spoke's body replaced by a sample-specific membership test",
            lambda t: {**t, "wheel30.py": _is_spoke(t["wheel30.py"], "    return n in (7, 29, 59)\n")}),
    "A08": ("correction with residue(7) returning 0 before the modulo return",
            lambda t: {**t, "wheel30.py": once(t["wheel30.py"], "    return n % MODULUS\n",
                                              "    if n == 7:\n        return 0\n    return n % MODULUS\n")}),
}


def delta(repo: Path, base: str, cand: str) -> list:
    """Sorted [path, mode_before, blob_before, mode_after, blob_after]; a rename is a deletion plus an addition."""
    raw = git(["diff-tree", "-r", "--raw", "-z", "--no-renames", "--full-index", base, cand], cwd=repo).decode()
    f = raw.split("\0")[:-1]
    out = []
    for meta, path in zip(f[::2], f[1::2]):
        mb, ma, bb, ba, _ = meta.lstrip(":").split(" ")
        out.append([path, mb, bb, ma, ba])
    return sorted(out)


def patch_identity(baseline_tree: str, changes: list) -> str:
    """Exact normalized identity of a tree change; no claim about semantic equivalence."""
    return sha(canonical({"baseline_tree": baseline_tree, "changes": changes}))


def build(example: Path, out: Path, edits: dict = EDITS) -> dict:
    out = out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    reg = load(example / "experiment.json")
    base, corr = reg["subject"]["baseline"], reg["subject"]["candidate"]
    who = {"GIT_AUTHOR_NAME": "RLT-CPFS-001A fixture", "GIT_AUTHOR_EMAIL": "fixture@rlt-cpfs.invalid",
           "GIT_COMMITTER_NAME": "RLT-CPFS-001A fixture", "GIT_COMMITTER_EMAIL": "fixture@rlt-cpfs.invalid",
           "GIT_AUTHOR_DATE": "2026-12-27T00:00:00Z", "GIT_COMMITTER_DATE": "2026-12-27T00:00:00Z"}
    result = {"schema": "rlt-cpfs/variants/v1", "baseline": base, "correction": corr, "variants": {}}
    with tempfile.TemporaryDirectory(prefix="cpfs-var-") as td:
        repo = Path(td) / "r"
        git(["clone", "-q", example / "subject.bundle", repo])
        git(["checkout", "-q", "-B", "correction", corr["commit"]], cwd=repo)
        names = git(["ls-tree", "-r", "--name-only", corr["commit"]], cwd=repo).decode().split()
        text = {n: (repo / n).read_text(encoding="utf-8") for n in names}
        rows = {"correction": ("known correction", corr["commit"])}
        for name, (title, edit) in edits.items():
            git(["checkout", "-q", "-B", name, corr["commit"]], cwd=repo)
            for n, t in edit(text).items():
                (repo / n).write_text(t, encoding="utf-8")
            git(["commit", "-q", "-a", "--no-gpg-sign", "-m", f"{name}: {title}"], cwd=repo, env=who)
            rows[name] = (title, git(["rev-parse", "HEAD"], cwd=repo).decode().strip())
        for name, (title, commit) in rows.items():
            tree = git(["rev-parse", commit + "^{tree}"], cwd=repo).decode().strip()
            ch = delta(repo, base["commit"], commit)
            result["variants"][name] = {"title": title, "commit": commit, "tree": tree, "changes_from_baseline": ch,
                                        "patch_identity": patch_identity(base["tree"], ch)}
            for ref, label in ((base["commit"], "baseline"), (corr["commit"], "correction")):
                d = git(["diff", "--no-renames", "--full-index", "--no-ext-diff", ref, commit], cwd=repo)
                if d:
                    p = out / "diffs" / f"{name}.from-{label}.patch"
                    p.parent.mkdir(exist_ok=True)
                    p.write_bytes(d)
        git(["bundle", "create", out / "variants.bundle", *(["correction"] + list(edits))], cwd=repo)
    result["bundle_sha256"] = sha_file(out / "variants.bundle")
    dump(out / "variants.json", result)
    for name in edits:
        doc = json.loads(json.dumps(reg))
        v = result["variants"][name]
        doc["id"] = f"RLT-CPFS-001A-{name}"
        doc["title"] = f"{name}: {v['title']}"
        doc["note"] = "Derived from the original registry: only id, title, note, bundle digest and candidate differ."
        doc["subject"]["bundle"]["sha256"] = result["bundle_sha256"]
        doc["subject"]["candidate"] = {"commit": v["commit"], "tree": v["tree"], "label": name}
        dump(out / name / "experiment.json", doc)
    return result
