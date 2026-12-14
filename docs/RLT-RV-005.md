# RLT-RV-005 — Sandbox compatibility and isolation regression

Status: implemented on branch `rlt-rv-005` (from `rlt-oxi-001` `d21905cbce43cba95ba9380fc659d448f199d8f5`); independent VPS acceptance pending; `main` unchanged.

## Registered failure

Independent RLT-OXI-001 replay on the VPS (Ubuntu 22.04.5 LTS, Python 3.10.12, non-root, namespace preflight PASS): one RLT-RV regression failure, `tests.test_replay.ReplayPropagation.test_clean_tree_passes`. The RV-004 assessment without RLT was expected INCONCLUSIVE (exit 3); the observed result was INVALID (exit 2), with `IsolationUnavailable: rv-sandbox: cannot make /snap/core20/2922 read-only`, under system Python and under a virtual environment alike. The mount record:

```
44 29 7:1 / /snap/core20/2922 ro,nodev,relatime shared:22 - squashfs /dev/loop1 ro,errors=continue,threads=single
```

## Findings

**A. Locked per-mount flags (root cause, confirmed).** The sandbox ran `mount -o remount,bind,ro "$m"` for every inherited mount. When a mount namespace is copied into a less privileged user namespace, the kernel locks each inherited mount's `nosuid`, `nodev`, `noexec` and atime flags, plus `ro` where it is already set. util-linux 2.37 (Ubuntu 22.04) implements that command with mount(2), passing `MS_REMOUNT|MS_BIND|MS_RDONLY` without `MS_NODEV`, which is a request to clear the locked `nodev`. The kernel refuses with EPERM, although the Snap mounts are already read-only. util-linux ≥ 2.39 uses `mount_setattr(2)`, which changes only the read-only attribute, so the defect stays hidden on newer systems. Reproduced here with a direct mount(2) call in a nested user namespace (test `test_kernel_refuses_rv004_remount_of_locked_read_only_mount`).

**B. Virtual-environment paths (review item, confirmed independently).** The sandbox bound `sys.prefix` back when it lay under a hidden directory, while the probe required `/home` and `/root` to be empty. With a virtual environment under `/home`, or an interpreter installed under the home directory, the probe reported a leak and isolation was declared unavailable. The diagnostic wrongly blamed user namespaces. Under `/tmp` the restored directory was immediately covered by the scratch tmpfs. Reproduced against the baseline as a non-root user with a Python 3.10 virtual environment under `/home`: `test_clean_tree_passes` fails with `expected INCONCLUSIVE (3), got 2`, the registered symptom.

**C. Host write escape (found during the review).** The subject ran as uid 0 of its user namespace with a full capability set. It could unmount the tmpfs that hides `/home`, remount `/` read-write and write into the host user's home directory (demonstrated, then fixed; test `test_subject_cannot_unmount_remount_or_write_host`). On the VPS this would have let subject code modify the invoking user's own files, such as its shell start-up files.

## Correction

`src/rlt_rv/compare/nsinit.py` (new) is the first process inside the namespaces. The sandbox's own interpreter runs it (`-I -S -B -c`). It sets up the layout with direct mount(2) calls, so the result does not depend on the util-linux version:

- **Parsing.** `/proc/self/mountinfo` is read as bytes and octal escapes (`\040`, `\011`, `\012`, `\134`) are decoded. These records fail closed: a malformed escape, a missing separator, a wrong field count, an empty field, a non-numeric or duplicate mount ID, a relative mount point, or per-mount options that do not state exactly one of `rw`/`ro`.
- **Per-mount, not superblock.** Only field 6 (per-mount options) decides whether a mount is read-only. A writable mount of a read-only filesystem is still remounted, and a read-only mount of a writable filesystem is already secure.
- **Reachability by mount ID.** Each mount point is opened with `O_PATH|O_NOFOLLOW`, and fdinfo `mnt_id` must equal the record's ID. Mounts stacked under another mount, or under a mount on an ancestor directory, are unreachable by path and left alone. Lookup failures (ENOENT, EACCES, …) mean the mount is unreachable for the subject too, as in RV-004.
- **Already read-only mounts are kept** (Snap SquashFS: no remount attempted).
- **Writable mounts** are remounted `MS_REMOUNT|MS_BIND|MS_RDONLY` with their per-mount `nosuid`, `nodev`, `noexec`, atime mode (`noatime`/`relatime`/strict), `nodiratime` and `nosymfollow`. An unknown per-mount option on a writable mount is ambiguous and fails closed.
- **Proof.** After each pass mountinfo is read again, and every reachable mount must be `ro`. The exceptions are the sandbox's own `/proc`, `/dev/shm` and `/tmp` scratch, exempt only by mount ID. Otherwise the run ends with exit 125 and a `rv-sandbox:` diagnostic.
- **Hidden directories.** `/home`, `/root`, `/var/tmp` and `/run/user` are covered by tmpfs mounts that are now read-only, as is `/mnt`. `/tmp` is the 64 MiB scratch.
- **Interpreter exposure** (`sandbox.exposed_interpreter_files()`). The sandbox runs `realpath(sys.executable)`, which for a symlinked virtual environment is the base interpreter, so no part of such an environment is needed. When files lie in hidden directories, only these return, read-only at their own paths: the executable, its installation prefix (`base_prefix`/`base_exec_prefix`), and, for a `venv --copies` executable, the environment's `pyvenv.cfg`. That file is needed because a relocatable CPython cannot find its standard library without it. The probe accepts exactly the skeleton leading to these files.
- **Privileges.** Before exec, the bounding, ambient, inheritable, permitted and effective capability sets are emptied and `no_new_privs` is set; both are checked from `/proc/self/status`. The probe additionally confirms that remounting `/`, `/usr` and `/mnt/rv/work` writable and unmounting `/tmp`, `/home` and `/proc` all fail.

Preserved without change: the process, network and PID isolation, the scrubbed environment, the resource limits, the wall-clock kill, the bounded output capture, `run_isolated`/`probe`/`interpreter`/`IsolationUnavailable` signatures, and the exit 125 for setup failures. A command that cannot be executed still exits 127 (126 for EACCES), as with the previous `sh -c 'exec …'`. Not modified: the RLT pins (`58f1d40…`, `5b89f97…`, SDK `06763c7…`), the RV-004 assessment and its digest, the RLT-OXI-001 evidence, `spec/verification-outcomes.json` 1.0.0, the SDK and the mathematical kernel identities. `describe()` gains `privileges` and `interpreter_exposure`. `environment` is excluded from `assessment_sha256`.

## Tests (`tests/test_sandbox_mounts.py`, 26)

Simulated (no namespaces; a fake kernel enforcing the flag-locking rule): the recorded VPS record; twelve already-read-only Snap mounts kept with only `/` remounted; the RV-004 remount refused on the Snap record and the corrected flags accepted; a writable mount secured; a writable mount that cannot be secured; a remount that changes nothing and is caught by verification; ambiguous records (12 kinds, plus a duplicate ID, an empty table and a blank line); escaped and non-ASCII paths; nested mounts; shadowed and unreachable mounts; a shadowed status re-checked at verification; per-mount versus superblock options; unknown options; atime modes; own mounts exempt only by ID.

Actual Linux namespaces: mounts made in an outer user namespace and inherited, and locked, by the sandbox. tmpfs stands in for SquashFS because unprivileged namespaces cannot mount SquashFS; the per-mount flags and the locking are the same. Covered:

- the kernel refuses the RV-004 remount with EPERM and accepts the carried flags;
- a read-only SquashFS-shaped mount, a writable `nosuid,nodev,noexec,noatime` mount, a path with space, backslash and tab, nested mounts, and a stacked mount: all secured or left unreachable, proved from the subject's own mountinfo;
- negative controls: locked flags stripped, and a writable mount left behind, are both refused with exit 125 and no subject output;
- host write prevention: no capabilities, `no_new_privs`, and every unmount, remount and host write fails;
- system Python, plus symlinked and `--copies` virtual environments under `/tmp` and under the home directory;
- `RLT_RV_EXTRA_PYTHONS` adds further interpreters, such as one installed under the home directory.

## Results in this environment

Ubuntu 24.04.5, kernel 6.18, util-linux 2.39.3, two cores. The simulated mount tests are separate from the actual-namespace tests above.

| Run | Result |
|---|---|
| `tests/` from source, root, Python 3.13 | OK |
| `scripts/replay.sh`, root, both RLT pins | REPLAY PASS (8 stages), RV-004 digest `7afbdb9f…5e306b63` identical |
| `scripts/replay.sh`, non-root, Python 3.10.20 installed under `/home`, both RLT pins | REPLAY PASS, digest identical |
| `test_clean_tree_passes`, non-root, Python 3.10 venv under `/home` | baseline `d21905c`: FAIL (`got 2`); `rlt-rv-005`: OK |
| same, venv under `/tmp` | baseline OK; `rlt-rv-005` OK |
| `tests/test_sandbox_mounts.py` incl. Python 3.10 under `/root`, `/opt` and `/home` | OK |
| `tests/` non-root, Python 3.10 venv under `/home`, both RLT roots, OxiLean unset | 195 tests OK (2 skipped: OxiLean optional) |
| `sdk/scripts/acceptance.sh`, root and non-root (SDK on Python 3.10.20 under `/home`), `oxilean-verify` rebuilt (digest `f6b54318…`, as registered in RLT-OXI-001) | SDK ACCEPTANCE: PASS (13 checks), D5–D7 digest equals the RV-004 reference |

Not reproducible here: an actual Snap SquashFS mount, and util-linux 2.37 (this host's mount tool uses `mount_setattr`). The correction no longer calls the mount tool at all, and the kernel's EPERM is reproduced directly with mount(2).

## Consolidated acceptance

```sh
sh scripts/rv005-acceptance.sh
```

Identities; sandbox tests with system Python; virtual environments under `$HOME` and `/tmp` (including `test_clean_tree_passes`); the full replay; the SDK acceptance. Set `RLT_SDK_OXILEAN_VERIFY` as for RLT-OXI-001.

## Remaining limitations

- Namespace isolation remains a developer-preview boundary, not hardened against arbitrary hostile code: system directories are readable; there is no seccomp filter; the kernel attack surface of an unprivileged user namespace remains.
- Mounts unreachable by path are not remounted (as in RV-004). A subject with no inherited file descriptors cannot reach them.
- The run directory and interpreter files are bound non-recursively. A source directory with locked submounts underneath is refused (EINVAL, fail closed), not exposed.
- An interpreter whose installation prefix lies in a hidden directory exposes that whole prefix read-only (its standard library and any packages installed there).
- Requires `fdinfo` `mnt_id` (Linux ≥ 3.15) and Python with `ctypes`.
