# RV-DEV-016: assessment of the native Lean engine

2026-12-24. **Assessment complete, held for Dan's review.** Developer evidence from the cloud workspace. The [registration](RV-DEV-016-REGISTRATION.md) builds on it.

Read: Priority Register revision 19 (`1e7153b`), accepted code `5b8a95e` (SDK-004C `59a69fb` plus the accepted O1 change), the RLT-RV-006 series up to 006C amendment 004 (`3249722`), and the Studio 003–005 roadmap with amendment 001 (`cdaf075`).

## Result

**The gap is confirmed.** The accepted `lean` engine reports that a file compiled. It names no theorem, axiom or Lean version, and it says so: "lean exit 0".

29 [probes](evidence/rv-dev-016/probes/results.json) ran twice with identical bytes, on Lean 4.35.0 and 4.37.1.

| Class | Probes |
|---|---|
| already as the target asks | 1 |
| gives an outcome the target excludes | 11 |
| no means to state it | 1 |
| documented boundary | 2 |
| facts about the tools | 14 |

RV-DEV-016 is newer than the accepted code, so these are gaps against a new target. Earlier acceptances stand within their scope.

## Two findings in accepted code

Both concern accepted files, so each needs its own correction. **Neither is corrected here.**

**A1. The accepted OxiLean adapter recognises axioms by name alone (probe I05).** I altered an export so that an axiom *named* `propext` states 2 + 2 = 5. With a registered statement digest the adapter answers `VERIFIED_PASS` for the theorem 2 + 2 = 5.

- With a challenge file instead of a digest, it answers `NOT_ESTABLISHED`.
- Under its honest name, the same axiom is refused.
- None of the 17 exports tracked at `5b8a95e` declares a standard axiom, so none is affected (I06). Exports in other research repositories are unchecked.
- The genuine axioms have the same identity in both Lean versions, so they can be pinned.

**A2. The accepted closure leaves out constants that literals rest on (I04).** Lean's kernel unfolds a string literal through `String.ofList` and `Char.ofNat`. RLT's reader omits both from "everything the theorem rests on".

## What the accepted `lean` engine lets through

Each of these gives `PASS`, and the requirement becomes `VERIFIED_PASS`:

| Probe | File |
|---|---|
| N03, N04 | no theorem at all; the theorem under another name |
| N05, N06 | another statement; the same words over a changed definition |
| N07 | `sorry`, with its warning switched off |
| N08, N09 | a declared axiom that assumes the claim; `native_decide` |
| N10 | a false theorem added without a kernel check |
| N11 | a printed line that imitates `#print axioms` |

Stored results are also reused after an imported module or the Lean version changes (N12, N13). The overall verdict then stays `INCOMPLETE`.

## The six questions

### Theorem identity

- **An absent theorem looks like success.** `leanexport` prints a panic, exits 0 and writes an empty export. Lean's checker then says it "accepts the solution" (T02).
- The checker answers for the whole file and names nothing (T03). The accepted outcome specification takes a result only from a verdict that names the declaration, so this answer cannot serve.
- The native kernel can answer per declaration through Lean's own library. An exploratory program of 44 lines did so (X01).

### Statement extraction

- The statement has to be read from the export. The line `2 + 2 = 5` can be proved without any axiom when the file redefines addition (I03).
- A digest of the statement alone misses a changed definition; a digest that includes definitions catches it (I01).
- Renaming a bound variable changes both of those digests. The accepted `kernel` profile of `rlt_rv.correspondence` already ignores such names.
- The statement identity is the same on both Lean versions.

### Axiom dependencies

- `#print axioms` reported "does not depend on any axioms" for 2 + 2 = 5, built on a forged theorem (T01). By its [source](https://github.com/leanprover/lean4/blob/v4.37.1/src/Lean/Util/CollectAxioms.lean) it also reads stored lists for imported modules.
- The axioms have to be computed from the export, by RLT's reader.
- They depend on the Lean version. One unchanged source needs `propext` and `Quot.sound` on 4.35.0, and also `Classical.choice` on 4.37.1 (I02).

### Compiler trust

- `native_decide` adds one axiom per use. All three kernels accept it like any other axiom (K01).
- `implemented_by` replaces the compiled code and leaves no trace in the export (R01). A report can say "not observed", and never "none".

### Termination evidence

| Definition | In the export |
|---|---|
| structural recursion | ordinary definition through `Nat.brecOn` |
| well-founded recursion | through `WellFounded.Nat.fix` |
| `partial_fixpoint` | through `Lean.Order.fix`; may be `none` for ever |
| `partial` | an opaque constant with the recursion removed |

These forms describe the logical function. **None shows that the compiled program returns.** Evidence of termination stays with the statement forms of 006B2.

### Reproducibility

- Two builds in different folders give identical compiled files and exports (T07).
- Exports differ between Lean versions, while the statement identity stays the same.
- Reading a source file runs any program it contains (T05), so source needs isolation.

## Three kernels, three different observations

| | Native Lean | OxiLean | Pinned Nanoda |
|---|---|---|---|
| Reads | source, compiled module, or export | export | export |
| Bundled answer | whole file | each record | each declaration |
| Proof over a rejected dependency (K01) | whole file rejected | own FAIL | own PASS, closure FAIL |
| **Unsafe definition (T06)** | **"accepts", after skipping it** | **FAIL** | **refused, ERROR** |
| String proof on 4.35.0 (T04) | **accepts from source, rejects from the export** | PASS | PASS |
| `sorry` or a declared axiom | accepts | accepts | accepts, as configured |
| Resource limits | typed replies, or a crash | fuel; can misreport as rejection (F1, acceptance pending) | stack and memory |

- **Native Lean disagrees with itself in T04.** My per-declaration program, using the same 4.35.0 kernel in file order, accepts the export. So the difference comes from how the bundled tool drives the kernel. Version 4.37.1 loads the constants behind string literals first, and accepts.
- **All three read one export.** Agreement leaves the exporter and RLT's reader unconfirmed.
- **Agreement has failed in practice.** In July 2026 a forged proof passed both Lean's kernel and Nanoda through two separate defects ([account](https://postcutoff.com/e/2026-07-28-lean-kernel-soundness-bug-collatz/), [CVE-2026-72844](https://www.openwall.com/lists/oss-security/2026/10/26/2)). A second kernel defect is [CVE-2026-72711](https://seclists.org/oss-sec/2026/q4/380). Both are reported fixed in Lean 4.32.2. Pinned Nanoda contains its own correction, `ee55844`.
- Lean 4.35.0 to 4.37.x bundle a `nanoda_bin`. It belongs to the same family as pinned Nanoda and adds no second confirmation.

## Limits

- Fixtures are small. Mathlib-sized modules, run time and memory remain unmeasured.
- OxiLean and Nanoda are developer builds from the pinned sources. Their executable digests differ from those accepted on the VPS.
- The exploratory program is a feasibility probe and no part of an implementation.
- I did not run the published exploits.

## Reproduce

```sh
python3 -m venv v && v/bin/pip install ACCEPTED ACCEPTED/sdk        # ACCEPTED: a checkout of 5b8a95e
v/bin/python -I docs/evidence/rv-dev-016/probes/probes.py --accepted ACCEPTED \
  --lean LEAN_4.35.0 --lean LEAN_4.37.1 --oxilean oxilean-verify --oxilean-provenance build-provenance.json \
  --nanoda rlt-oxi-nanoda-perdecl --out results.json
```

The result holds the digests of every tool used.
