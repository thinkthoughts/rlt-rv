# RLT-RV-006B3: trust boundary

2026-12-24. Applies to candidate `ddc92bc129598c18226c4cfd149d57b24615c6d5`.

## The limitation

**A hostile process running as the same user can forge a report that the caller accepts.** The contract claims neither cryptographic authenticity nor isolation from an adversary.

> The caller accepts any report that meets the twelve conditions, **whoever wrote it.**

This is by construction, and visible in the candidate's own tests: in control I01 a stand-in program, rather than the checker, writes a complete report and receives a verdict.

Such a process has everything it needs:

- **The invocation identifier** is passed on the command line, where other processes can usually read it.
- **The report folder** is private to the user, and so open to every process of that user.
- **The digests** use no secret. Anyone can compute them.
- **The checker's identity** is stated by the report itself.
- It could also change the installed package, the caller, the record or the registered digest.

## What each safeguard is for

| Safeguard | Detects | Gives no assurance of |
|---|---|---|
| Random identifier | an old report, or one from another invocation | who wrote the report |
| Record digest | a report about another record | where the caller got the registered digest |
| Report digest | accidental damage | authenticity |
| Checker version and source digest | a report from another installed version | that this code really ran |
| Private folder | mix-ups with other users and other runs | protection from the same user |
| Process group and time limit | hanging or crashed runs | containment of a process that wants to escape |

## Words to use

- Fitting: *bound to the invocation*, *detects stale, mixed-up and damaged reports*, *fails closed*.
- To be avoided: *authenticated*, *signed*, *tamper-proof*, *secure against forgery*, *isolated*, *sandboxed*.

## Use

Run the caller and the checker under an account whose other processes are trusted, and keep registered digests where that account cannot change them.

Stronger assurance would need its own registration, for example a separate account or machine for the checker, and signatures with a key that the caller's account cannot read. Neither is planned here.
