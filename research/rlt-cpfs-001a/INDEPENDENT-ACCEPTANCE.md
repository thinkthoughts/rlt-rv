# RLT-CPFS-001A independent VPS acceptance

For an operator distinct from the developer. It runs A01 to A19 fresh, including A07 and A05 with the private fixture, then decides A20. Everything runs on the frozen candidate, never on the branch head.

Needs: Linux x86_64 with unprivileged user namespaces, an ordinary user account, Python 3.10 or later, git, util-linux, zstd, Rust (`rustup`), `age`, and about 4 GB free. The controls take about one minute; the optional self-tests take about five.

## 1. Frozen candidate

```sh
export PATH=/usr/local/bin:/usr/bin:/bin:$HOME/.cargo/bin
mkdir -p ~/cpfs-001a && cd ~/cpfs-001a
F=b4dfb3561d4ae5ab66f179e08203d9acb059c73d
git clone https://github.com/thinkthoughts/rlt-rv && git -C rlt-rv checkout --detach $F
git -C rlt-rv rev-parse 'HEAD^{tree}'     # 222c01f118de9b7b2f131b525094b76b30bce825
sha256sum rlt-rv/research/rlt-cpfs-001a/PRE-EXECUTION-MANIFEST.json   # 9643aa2430fedeec84bae1076bdea9065aa067e9d89058c00cb6ef444b033153
```

## 2. Genuine backends at their pins

An existing RLT checkout or Lean installation may be reused if it is exactly at the pin; preflight checks this.

```sh
git clone https://github.com/thinkthoughts/rlt rlt-audit
git -C rlt-audit checkout --detach 5b89f97a32f0628e5a810e3e47eb049352535107
(cd rlt-audit && cargo build --release --locked)

curl -fLO https://github.com/leanprover/lean4/releases/download/v4.21.0/lean-4.21.0-linux.tar.zst
sha256sum lean-4.21.0-linux.tar.zst       # developer observed 455c6df09d5bd54d2a51b137939c47e2dda816d512ac789c4b3642c9bf98bde8
mkdir lean && tar --zstd -xf lean-4.21.0-linux.tar.zst -C lean
```

The RLT binary digest may differ between hosts; record it, do not force it.

## 3. Preflight, before the private fixture is opened

```sh
RUN="python3 -I -B $PWD/rlt-rv/research/rlt-cpfs-001a/run.py"
$RUN preflight --stage independent --rlt-root "$PWD/rlt-audit" \
     --lean "$PWD/lean/lean-4.21.0-linux/bin/lean" --out "$PWD/preflight"
```

Expect exit 0 and `usable` true for sandbox, rlt and lean. Write down the printed preflight seal. On exit 3 a mandatory backend is missing: fix the host, then record a new preflight in a new directory. On Ubuntu 24.04 the sandbox may need `sudo sysctl -w kernel.apparmor_restrict_unprivileged_userns=0`.

Optional self-tests on an unregistered toy subject:
`CPFS_RLT_ROOT=$PWD/rlt-audit CPFS_LEAN=$PWD/lean/lean-4.21.0-linux/bin/lean python3 -I -B rlt-rv/research/rlt-cpfs-001a/tests/run_tests.py`

## 4. Open the held-out fixture

The candidate is frozen, so the custodian may now release the archive and password to the operator only. Never paste the password, the archive or any input into a developer or registration session.

```sh
umask 077; H=$(mktemp -d /dev/shm/holdout.XXXXXX)
sha256sum RLT-CPFS-001A-holdout-custody.tar.age   # abefd4088e94cee2ff5819eccc133c028df4988d238969818593580889a2c424
age -d RLT-CPFS-001A-holdout-custody.tar.age | tar -x -C "$H"
find "$H" -type f -size 752c -exec sha256sum {} +  # one file: a59f327ec134549ab6980b87afe7c378b0d7e9c9d3ef929a879d2cf1954730ef
```

Set `FIXTURE` to that file's path. If the digest differs, stop: A07 and A05 stay BLOCKED, and no replacement inputs may be generated under this commitment.

## 5. Independent run

```sh
$RUN run --stage independent --preflight "$PWD/preflight" --preflight-seal PREFLIGHT_SEAL \
     --holdout "$FIXTURE" --operator "NAME" --allow-exec --out "$PWD/run-independent-1"
$RUN verify "$PWD/run-independent-1"
```

Expect exit 0, `PASS 19  FAIL 0  BLOCKED 0  NOT_RUN 1`, then `VERIFIED`. Exit 1 is a failed control, exit 3 a blocked one, exit 2 a refusal with nothing measured.

## 6. A20: comparison with the developer record

`EVIDENCE_COMMIT` is the evidence commit named in the developer's handoff message.

```sh
git -C rlt-rv worktree add --detach "$PWD/developer-evidence" EVIDENCE_COMMIT
$RUN adjudicate --operator "NAME" --independent "$PWD/run-independent-1" --out "$PWD/adjudication-1" \
     --developer "$PWD/developer-evidence/research/rlt-cpfs-001a/evidence/developer/run-1" \
     --developer-seal 9142898ab0c72fa1e60c3d5bb8e91e9e5d94625cf0f6d094262d2233b3a269df
```

Expect exit 0 and `A20 PASS REPLAY_MATCH; independent controls 20/20`. The record lists the 17 controls compared with the developer, the two closed only by this stage (A05, A07), and every host difference.

## 7. Judgement and custody

- Read the raw evidence as well as the matrix: `evidence/controls/*/record.json`, the Lean outputs under A14 to A17, and `private-holdout/raw-results.json` for all 24 inputs on both the correction and the mutant.
- Report shared tools, infrastructure and prior knowledge. Agreement on the canonical matrix covers its explicit fields only.
- `private-holdout/` contains the inputs. Keep it out of anything returned or published until the owner approves disclosure. The rest of the run directory contains none of the held-out inputs and binds the private results by seal.
- Then remove the opened fixture: `rm -r "$H"`. Keep the encrypted archive.
- Keep every run. After a FAIL or a mismatch, preserve the directory and report it. A rerun uses a new output directory, and changed expectations need a registered amendment.

001A meets its registered criterion only with 20/20 across this stage. The acceptance decision, publication, 001B, any merge and any upstream contact remain with the owner.
