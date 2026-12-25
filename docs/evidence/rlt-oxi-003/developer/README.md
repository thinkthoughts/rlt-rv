# Developer replay, 2026-12-24

`part-a` and `part-b` are complete output directories of [acceptance.sh](../acceptance.sh), each sealed by its own `SHA256SUMS`, from clean clones run by an ordinary user on Linux with Python 3.13. `live/` holds full evidence for ten targets on real kernels.

| Kernel | Developer build, SHA-256 |
|---|---|
| OxiLean 0.1.7 | `3da2217d5472811c74afec93ec96cdeb7ccf73b89cc7724da4276a2d58f6ce7f` |
| Nanoda, pinned | `693e601e28147e7f2c4a3652c77a67381c3a9c30242af2a238fd47a73ac8c3ef` |
| Nanoda, patched candidate | `18b9e9ce85a9a9388ebd9f942ced38cfc090bf9e86d306bc1fa9f28eb878fb9d` |

In `corpus.json` the digests were measured by the run itself, since a corpus run records how a build behaves and accepts no target.
