#!/usr/bin/env python3
"""Recheck the three shareable findings from source text. Python 3.10+, no installs, no builds.
Usage: check_findings.py SP1_CHECKOUT"""
import re
import sys
from pathlib import Path

sp1 = Path(sys.argv[1])
ok = True


def report(name, passed, detail):
    global ok
    ok &= passed
    print(("CONFIRMED " if passed else "NOT CONFIRMED ") + name + ": " + detail)


def fib_mod(n, m=7919):
    a, b = 0, 1
    for _ in range(n):
        a, b = b, (a + b) % m
    return a, b


# F1: the example's recorded output belongs to a different input than the one in the code.
host = (sp1 / "examples/fibonacci/script/src/main.rs").read_text()
n = int(re.search(r"let n = ([\d_]+)u32;", host)[1].replace("_", ""))
said = tuple(int(re.search(rf"^// {v}: (\d+)", host, re.M)[1]) for v in "ab")
report("F1 stale example output", said != fib_mod(n) and said == fib_mod(1000),
       f"comment {said}; code input {n} gives {fib_mod(n)}; input 1000 gives {fib_mod(1000)}")

# F2: the examples lockfile lacks an edge its own workspace declares, so --locked is refused.
manifest = (sp1 / "slop/crates/merkle-tree/Cargo.toml").read_text()
lock = (sp1 / "examples/Cargo.lock").read_text()
entry = next(b for b in lock.split("[[package]]") if 'name = "slop-merkle-tree"' in b)
declared = bool(re.search(r"^rayon\s*=", manifest.split("[dependencies]")[1].split("\n[")[0], re.M))
report("F2 lockfile edge missing", declared and '"rayon' not in entry,
       f"manifest declares rayon: {declared}; lock entry lists it: {bool(re.search(chr(34) + 'rayon', entry))}")

# F3: for core proofs, the public-value hash comparison returns before SP1's core verifier path is called.
sdk = (sp1 / "crates/sdk/src/prover.rs").read_text()
body = sdk[sdk.index("fn verify_proof("):]
core = body[body.index("SP1Proof::Core(proof) =>"):body.index("SP1Proof::Compressed(proof) =>")]
report("F3 altered public values stop at the hash layer",
       "InvalidPublicValues" in core and "blake3_hash()" in core and "node.verify" not in core and
       body.index("node.verify(") > body.index("SP1Proof::Groth16(proof) =>"),
       "digest mismatch returns InvalidPublicValues; node.verify is called only afterwards")
raise SystemExit(0 if ok else 1)
