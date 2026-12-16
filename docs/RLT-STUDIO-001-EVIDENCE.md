# RLT-STUDIO-001 — candidate and developer evidence

**Candidate: `241163b5f8a4fb061cb9563ab1cac1ae757a6087`** (branch `rlt-studio-001`, from `d432ab1`). Later commits on the branch add this record only. Scope and boundaries: [RLT-STUDIO-001.md](RLT-STUDIO-001.md).

These are developer results. Independent VPS acceptance is pending, and nothing below replaces it.

## Run the independent acceptance

As the ordinary VPS user, with PATH as it normally is. Both directories are new.

```sh
export RLT_SDK_OXILEAN_VERIFY="$(find ~/.local/share/rlt-backends -name oxilean-verify -type f | head -n 1)"
S=$(mktemp -d ~/rlt-studio-001-source.XXXXXX); O=$(mktemp -d ~/rlt-studio-001-acceptance.XXXXXX); echo "$S $O"
git clone https://github.com/thinkthoughts/rlt-rv "$S" && cd "$S"
git checkout --detach 241163b5f8a4fb061cb9563ab1cac1ae757a6087
sh scripts/studio001-acceptance.sh "$O" \
   --candidate 241163b5f8a4fb061cb9563ab1cac1ae757a6087 2>&1 | tee ~/rlt-studio-001-acceptance.log
(cd "$O" && sha256sum -c --quiet SHA256SUMS && echo "record verified")
```

Expected last line of the procedure: `RLT-STUDIO-001 ACCEPTANCE: PASS (241163b5…)`, from 27 stages. Allow about an hour; nearly all of it is the accepted SDK-002 correction procedure, which runs first and unchanged (36 stages, with the nested SDK-003 gates).

- It stops before building anything when less than 6 GiB is free. The output held 654 MiB on Ubuntu 22.04.
- Nothing permanent is changed. Files and links below `~/.local/bin` and `~/.local/share/rlt-*` are listed before and after, and must be the same.
- The test browser and the few libraries a server lacks are unpacked inside the output directory, without root. If the browser cannot be prepared, the browser stages are `NOT_RUN` and the result is `INCOMPLETE`, never `PASS`.

To look at the candidate by hand afterwards, use the separate installation described in [studio/README.md](../studio/README.md).

## Results

| | Cloud workspace | GitHub Actions, bare `ubuntu:22.04` ([run 49716103021](https://github.com/thinkthoughts/rlt-rv/actions/runs/49716103021)) |
|---|---|---|
| Host | Ubuntu 24.04.5, Python 3.13.18, uid 30033 | Ubuntu 22.04.5, Python 3.10.12, uid 1000 |
| Both backends on PATH beforehand | yes, as links | no |
| Stages | 27 PASS, 0 FAIL, 0 NOT_RUN | 27 PASS, 0 FAIL, 0 NOT_RUN |
| S01–S08 | PASS | PASS |
| SDK-002 procedure, W01–W08 and nested G1–G7 | 36 PASS, 0 FAIL, 0 NOT_RUN | the same |
| Studio tests | 69 ran, 0 skipped: 58 API, 11 browser | the same |
| Wheels | byte-identical on both hosts ([digests](evidence/rlt-studio-001/cloud-workspace/wheels.sha256)) | |

The bare image has no browser libraries and no pip for the system interpreter. The Studio job also passes on the hosted runner with Python 3.10 and 3.13, and all five jobs of the earlier workflow pass on the same commit. The nested SDK-002 procedure recorded 18 skipped tests, as many as its independent acceptance did.

## What the stages rest on

- **S02**: each proof case is compared as a whole document with a direct `RLT().audit` of the same request.
- **S04**: with both checkers on PATH and in the SDK's variables, the SDK alone would use OxiLean; Studio runs neither, and stubs on PATH record that they were not started. With real builds, the executables in the evidence are those selected, by SHA-256. Pinned Nanoda on `ProjRecIndexed` keeps its three execution errors beside OxiLean's passes.
- **S07**: no accepted file changed. RV004 digest `7afbdb9fbcc2463b354b20d96df6b868f9fd4cd6b4b4c7241e8b38bd5e306b63` is reproduced through Studio, with one file +1 −1, three cases corrected, none regressed, six controls unchanged, and one negative control with a changed observation.
- **The tests notice.** Twenty-one single edits, each weakening one guard (host, origin, key, consent, plan, trust, identity, PATH, links, archives, storage), each made the relevant suite fail. This was run once, outside the procedure, on commit `12af97c`.

## Failures on the way

Each was found before this candidate and is kept here.

| Commit | Found by | Failure | Correction |
|---|---|---|---|
| `02bdb53` | first local run | the start-and-stop stage read a directory listing's headings as files | look into the directories |
| `12af97c` | both hosted Studio jobs | file inputs widened five pages beyond 320 px with that host's fonts | grid columns that can shrink; the layout sweep now also uses enlarged text, which reproduces the same five |
| `12af97c` | the bare Ubuntu job | `rlt-studio stop` waited for a server that had ended but was never collected by the container's first process | an ended process is not a live one; a test reproduces such a parent |
| `66b2a75` | hosted job, Python 3.10 | a test expected two studies made in the same second to be different packages; they were the same bytes | each test study has its own content |

The suites then passed four times in a row, and twice under heavy load.

## Blast radius

| Compared with `d432ab1` | |
|---|---|
| Accepted files changed | 0 |
| Files added by the candidate | 36 |
| Studio itself | 24 files, 2,992 lines |
| Tests | 7 files, 1,536 lines |
| Dependencies added | none |

## Open

- Independent acceptance. The cloud workspace and the hosted runners are both developer-side.
- Only Chromium was tested. Accessibility checks cover contrast, control names, keyboard use and reflow; nobody has tried it with a screen reader.
- The VPS's reach to the Python package index and to Playwright's download host is unknown here.

Records: [`evidence/rlt-studio-001`](evidence/rlt-studio-001). Screenshots: [`evidence/rlt-studio-001/screenshots`](evidence/rlt-studio-001/screenshots), taken by the browser tests.
