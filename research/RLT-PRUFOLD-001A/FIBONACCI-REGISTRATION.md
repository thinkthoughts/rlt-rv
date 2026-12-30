# RLT-PRUFOLD-001A-FIB — independent arithmetic and proof-statement study

Registered 2026-12-30 (America/Denver). Addendum to RLT-PRUFOLD-001A, supporting intake commit 1c6cb2c385b4b819c57a8a3fae85e58ca2971104. Independent RLT-FRO research; no Prufold involvement presumed. Prior exploratory source reading identified the guest recurrence and host verifier/interface. Environment discovery found Python 3.12.16; no lean, cargo or cargo-prove on PATH. These are pre-registration observations, not stage results.

## Source lock

SP1 fork commit 7534b7c89e2747b42a2b989abc9c2a7518118ab8:
- examples/fibonacci/program/src/main.rs (guest)
- examples/fibonacci/script/src/main.rs (host)
- crates/sdk/src/prover.rs, proof.rs, env/mod.rs, mock/mod.rs (interface)
The present specimen is a separate original arithmetic model of the observed recurrence. It does not alter SP1 or implement a cryptographic verifier.

## Leading specification

Let F_0=0, F_1=1, F_(k+2)=F_(k+1)+F_k and M=7919. For a u32 input n and guest completing n iterations, expected public values are (n, F_n mod M, F_(n+1) mod M) in that order. Each residue lies in [0,M). The source comment refers to n-1,n; this research explicitly fixes the convention and tests what the loop computes. Exclude unbounded integer Fibonacci as output, any proof of compiled guest correspondence from arithmetic alone, and any conclusion of real-world safety or Prufold implementation behavior. The mathematical recurrence proof is separate from code execution.

## Registered stages

F01: Extract exact source identity and demonstrate the recurrence relation by induction (mathematical argument; machine proof in RLT/Lean not claimed). Verify residues fit u32 addition: 2*(M-1)=15836 < 2^32. Record source blob IDs, toolchain availability.

F02: Implement two independent Python arithmetic routines: direct modular iteration corresponding to guest intent, and exact-integer fast doubling followed by mod. Compare pair outputs for all n=0..256, plus n=1000 and n=700000 (259 distinct cases). Expected all 259 agree; boundary oracle literals n=0:(0,1), n=1:(1,1), n=2:(1,2), n=3:(2,3), n=20:(6765,3027), n=21:(3027,1873) computed from small Fibonacci numbers (F22=17711). Correction rule: any preregistered literal mismatch is FAIL, not silently changed. Record exact source hash and controls. Run two times, deterministic JSON outputs equal. No resource-intensive loop above 700000.

F03: Validate a strict synthetic statement-record contract relative to independently supplied expected n; schema exactly n,a,b, with integer types (exclude bool), n in u32, residues in range, and pair exactly matching independently computed relation. Cap accepted request n at 700000 in this fixture only (not an SP1 limit). Use fixture n=20 with:
- valid expected record ACCEPT
- wrong n but correct pair for n=21 REJECT
- altered a REJECT
- altered b REJECT
- swapped residues REJECT
- unmodded values REJECT
- missing field REJECT
- extra field REJECT
- bool substituted for an integer REJECT
- negative input REJECT
- n outside fixture bound REJECT
- string value REJECT.
Each mutation one case; 12 cases, expected 1 accept / 11 reject. These are tests of a local arithmetic checker, not proof or verifier tampering. Reject malformed or mismatched records without claiming the mathematical statement false generally.

F04: Assurance boundary: every F02/F03 output is explicitly synthetic arithmetic evidence, no cryptographic proof status may be promoted to ACCEPT from a record label or arithmetic match. Native SP1 proof replay is BLOCKED if toolchain unavailable. Even if a valid arithmetic record exists, leave SP1 verification NOT_RUN/BLOCKED. Future replay requires separate exact pin of compiler, guest ELF, verification key, proof kind/mode, public-value encoding, expected statement, genuine verifier and version; independent acceptance must run actual genuine proof verification. No mock mode used for assurance, no backend substituted. RLT kernel formalization and Lean replay likewise separate, currently BLOCKED absent toolchains. No integration claim from formatting JSON.

F05: Publish source, deterministic result record and digest, exact execution commands, status ledger, and meeting handoff. Developer run is not independent VPS acceptance; invite independent replay.

Stop after local bounded fixture/evidence and planning genuine SP1 replay. No live service, keys, privacy-sensitive data, external prover fees, or deployment. Do not claim upgraded production security or competition.
