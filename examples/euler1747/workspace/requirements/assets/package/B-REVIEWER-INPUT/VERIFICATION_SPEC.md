# Synthetic reviewer input package (rlt-rv example fixture)

This package is a synthetic fixture shaped like the Euler 1747 reciprocal
verification pilot input (`B-REVIEWER-INPUT/`). Its requirement texts are
illustrative and describe no actual review.

Reviewers fill columns Status, Basis, Evidence and Notes of `COMPLIANCE.tsv`,
place evidence under `evidence/`, and freeze `SHA256SUMS.review`.

Status vocabulary: PASS, FAIL, BLOCKED, NOT_RUN.
Basis vocabulary: READ, VERIFIED, CITED (with qualifiers).
