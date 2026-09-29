# Selected-PE compile-only source probe

The local source transformation passes 17 tests. No compiler or runtime was invoked by this generator review.

Both fresh source trees retain the 40 by 25 layout and all 1,000 original tile assignments. Owners 0, 41, 519 and 999 retain their complete original assignment blocks. For the other 996 owners, the only change inside each block is the kernel filename literal, from `kernel.csl` to `stub.csl`. Restoring that literal reproduces the complete original block. Global layout context remains identical. Every original source file except `layout.csl` remains byte-identical; `stub.csl` is the only added file. The preserved source inventories are reread and verified after generation.

Each stub declares the original kernel parameter types, imports only the memcpy module, binds every layout export with the original pointer element type or function signature, and uses one-word pointer backings. These extents deliberately do not implement the workload ABI. The generated grids must never be executed. They cannot establish workload correctness or full-grid memory fit.

## Preserved local outputs

| Item | SHA-256 |
| --- | --- |
| `selection.py` | `3525b4794f1d80591e206d2e0287b4959b0d7842bc9788cb072328372071ac4a` |
| `test_selection.py` | `204da41cb61617653f5b5210a24d57f4b7177f31976d30618cc85aaf2a15a33c` |
| `baseline-selected-v1/selection.json` | `31dfbffc3de2ebf4e8a851f7491244b4682c46b47c772488f6d46fe48f96b1b0` |
| `candidate-selected-v1/selection.json` | `39f4a07293bdf2df0d5e0208a204ac09a27708eba751005e71de2c4d854d2bd6` |
| Baseline generated source inventory | `216b57e6dd018493277ece2b5b9a4dc835c91f97c4b5b9db6863b3f3597bd043` |
| Candidate generated source inventory | `d2cb3d24f143b5a49a4b42312479041af65a5d7a18aa8d0ea570a2b63e4c0bae` |

`tests-launch-v1` preserves the 17-test result. Separate `baseline-generation-launch-v1` and `candidate-generation-launch-v1` preserve generation captures. Each source tree contains 1,010 files, including the stub. Inventory identities are hashes of canonical inventory JSON, not archive hashes.

## Compiler-side admission remains separate

The source proof does not establish compiler acceptance, identical selected-PE linked code, or a valid memory result. The paired probe must first accept the baseline compile, identify exactly the four real matrix owners in its linked images, and verify their matrix payloads against the frozen initializer manifest. Runtime-helper and stub ELFs must be distinguished from those four images. The candidate then needs the same owner and payload checks before a per-owner section and symbol comparison. Differences caused by compile-only stub context remain a possible confounder until the baseline images are compared with the preserved full-grid images.

Any candidate link failure without usable linked images leaves its excess size unquantified. A selected-PE pass cannot qualify the other 996 owners or replace a later full-grid memory gate.
