"""Classes of Lean axioms, by name (RV-DEV-013, extension F). A class says what a proof trusts, never whether that is sound."""

from __future__ import annotations

import re

STANDARD = ("propext", "Classical.choice", "Quot.sound")
ADMITTED = "sorryAx"
OLDER_COMPILER = ("Lean.ofReduceBool", "Lean.ofReduceNat", "Lean.trustCompiler")
# Lean 4.35 (src/Lean/Meta/Native.lean, nativeEqTrue): native_decide and bv_decide add one axiom per use, named
# <declaration>._native.<tactic>.ax…, asserting what compiled code returned. Any tactic name counts.
NATIVE = re.compile(r"(?:^|\.)_native\.(?:[^.]+\.)+ax[^.]*\Z")
CLASSES = ("standard", "compiler", "admitted", "other")


def classify(name: str) -> str:
    if name in STANDARD:
        return "standard"
    if name == ADMITTED:
        return "admitted"
    return "compiler" if name in OLDER_COMPILER or NATIVE.search(name) else "other"


def listing(names) -> dict[str, list[str]]:
    """Every class, empty ones included, with its names sorted."""
    out: dict[str, list[str]] = {c: [] for c in CLASSES}
    for n in sorted(set(names)):
        out[classify(n)].append(n)
    return out
