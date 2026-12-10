#!/usr/bin/env python3
"""Independent finite check for the Euler 1747 statement (rlt-rv example engine input).

A = positive integers all of whose prime factors are 1 mod 4 (1 included).
Claim checked: every n with n % 4 == 2 and 2 <= n <= N equals a + b with a, b in A.
Usage: euler1747_sieve.py N        Output ends with 'RESULT PASS' or 'RESULT FAIL'.
"""
import sys


def main(limit: int) -> int:
    spf = list(range(limit + 1))
    i = 2
    while i * i <= limit:
        if spf[i] == i:
            for j in range(i * i, limit + 1, i):
                if spf[j] == j:
                    spf[j] = i
        i += 1
    in_a = bytearray(limit + 1)
    in_a[1] = 1
    for m in range(2, limit + 1):
        p = spf[m]
        in_a[m] = 1 if (p % 4 == 1 and in_a[m // p]) else 0
    elems = [a for a in range(1, limit + 1) if in_a[a]]
    failures = []
    checked = 0
    for n in range(2, limit + 1, 4):
        checked += 1
        half = n // 2
        for a in elems:
            if a > half:
                failures.append(n)
                break
            if in_a[n - a]:
                break
        else:
            failures.append(n)
    print(f"bound N = {limit}; |A cap [1,N]| = {len(elems)}; values n = 2 mod 4 checked: {checked}")
    print(f"failures: {len(failures)}" + (f" first {failures[:10]}" if failures else ""))
    print("RESULT", "PASS" if not failures else "FAIL")
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main(int(sys.argv[1])))
