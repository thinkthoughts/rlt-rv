#!/usr/bin/env python3
"""RLT-PRUFOLD-001A-FIB: arithmetic-only, deterministic synthetic fixture."""
import hashlib
import json
from pathlib import Path

M = 7919
MAX_N = 700_000

def modular_loop(n):
    a, b = 0, 1
    for _ in range(n):
        a, b = b, (a + b) % M
    return a, b

def exact_pair(n):
    """Exact integer doubling identities, then callers reduce modulo M."""
    if n == 0:
        return 0, 1
    a, b = exact_pair(n // 2)
    c = a * (2 * b - a)
    d = a * a + b * b
    return (c, d) if n % 2 == 0 else (d, c + d)

def independent_pair(n):
    a, b = exact_pair(n)
    return a % M, b % M

def record(n):
    a, b = independent_pair(n)
    return {"n": n, "a": a, "b": b}

def accept_statement(expected_n, obj):
    if type(expected_n) is not int or not 0 <= expected_n <= MAX_N:
        return False
    if type(obj) is not dict or set(obj) != {"n", "a", "b"}:
        return False
    if any(type(obj[k]) is not int for k in ("n", "a", "b")):
        return False
    if not 0 <= obj["n"] <= min(MAX_N, 2**32 - 1):
        return False
    if obj["n"] != expected_n:
        return False
    if not (0 <= obj["a"] < M and 0 <= obj["b"] < M):
        return False
    return (obj["a"], obj["b"]) == independent_pair(expected_n)

def main():
    cases = list(range(257)) + [1000, 700000]
    matches = []
    for n in cases:
        direct, exact = modular_loop(n), independent_pair(n)
        matches.append({"n": n, "loop": list(direct), "exact": list(exact), "match": direct == exact})
    literals = {0:(0,1), 1:(1,1), 2:(1,2), 3:(2,3), 20:(6765,3027), 21:(3027,1873)}
    literal_checks = [{"n":n,"expected":list(v),"observed":list(independent_pair(n)),
                       "match":independent_pair(n)==v} for n,v in literals.items()]
    good = record(20)
    controls = [
        ("valid", good, True),
        ("wrong_n_correct_pair", record(21), False),
        ("alter_a", {**good,"a":good["a"]+1}, False),
        ("alter_b", {**good,"b":good["b"]+1}, False),
        ("swap_residues", {**good,"a":good["b"],"b":good["a"]}, False),
        ("unmodded", {**good,"b":10946}, False),
        ("missing_field", {"n":20,"a":good["a"]}, False),
        ("extra_field", {**good,"label":"arithmetic"}, False),
        ("boolean", {**good,"a":True}, False),
        ("negative_input", {**good,"n":-1}, False),
        ("outside_bound", {**good,"n":MAX_N+1}, False),
        ("string", {**good,"a":str(good["a"])}, False),
    ]
    results = []
    for name, obj, expected in controls:
        actual = accept_statement(20, obj)
        results.append({"id":name,"expected_n":20,"record":obj,"expected":expected,
                        "observed":actual,"match":actual==expected})
    ok = all(x["match"] for x in matches+literal_checks+results)
    report = {
        "fixture":"RLT-PRUFOLD-001A-FIB",
        "evidence_kind":"synthetic_arithmetic_only",
        "source_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "modulus":M,
        "fixture_max_n":MAX_N,
        "arithmetic_cases":matches,
        "literal_controls":literal_checks,
        "record_controls":results,
        "summary":{"arithmetic_matched":sum(x["match"] for x in matches),
                   "arithmetic_total":len(matches),
                   "literal_matched":sum(x["match"] for x in literal_checks),
                   "literal_total":len(literal_checks),
                   "record_matched":sum(x["match"] for x in results),
                   "record_total":len(results),
                   "observed_accept":sum(x["observed"] for x in results),
                   "observed_reject":sum(not x["observed"] for x in results)},
        "cryptographic_verification":"NOT_RUN",
        "kernel_verification":"NOT_RUN",
        "runtime_correspondence":"NOT_ESTABLISHED",
        "developer_arithmetic_status":"PASS" if ok else "FAIL",
    }
    print(json.dumps(report,sort_keys=True,indent=2))
    return 0 if ok else 1

if __name__ == "__main__":
    raise SystemExit(main())
