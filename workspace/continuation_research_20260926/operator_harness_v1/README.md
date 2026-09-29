# Matched geometric QEq operator harness

This fixture measures a component of the solver. It does not establish full-solver convergence, full-solver speedup, general chemical coverage, or a publishable result.

## Fixed experiment

Both arms use the frame-997 represented FP32 Hessian (3,000 rows and 1,259,670 nonzeros), the previously frozen geometric ownership permutation, a 40-by-25 PE rectangle, and three complete rows per PE. The two changing inputs are checkpoint q55 followed by q48. They are remapped explicitly from the authenticated original checkpoint ordering into geometric ordering.

The matrix values and increasing geometric-column term order are identical between the dense and sparse arms. Sparse addressing replaces global vector columns with exact compact slots. The numerical oracle is recomputed in this new row order with separately rounded FP32 multiplication, addition, subtraction, and Neumaier correction.

One external `start` processes both preloaded input vectors. No host operation occurs between the two H applications. Setup validation is paid once. Per-PE clocks describe local phases. The separate root clock measures the common initial BOOT broadcast through the final DONE root hook, including setup and both H applications. It excludes the initial BOOT reduction and final broadcast delivery tail. Sums of phase maxima are not described as the measured total.

## Local validation completed

- Six fixture tests passed.
- An independent scalar audit checked all 6,000 expected output words, every matrix coefficient/coordinate, all 53,000 descriptor groups, and all arithmetic intermediate values.
- Seven synthetic SDK-boundary tests passed, including both complete raw capture paths, launch failure without retry, metadata corruption, output corruption, and non-root clock corruption.

These are local qualification results. No SDK execution or native performance result is claimed by this directory.

## Frozen files

| File | SHA-256 |
| --- | --- |
| `fixture-v1/manifest.json` | `c42a4aabb141ab81247bdc568d766f5694e326624c22f73de4c6623a91dddd14` |
| `fixture-v1/initialization.npz` | `a5dcd623cff8c0e24969ea3aac0018ee5eb82a41ce7d8e3ad39f377c5d72da8b` |
| `fixture-v1/inputs.npz` | `649ca5acf3302269af649b1058ff2e0069e1b0bc06b2e14980ab371479fac137` |
| `fixture-v1/oracle-LOCAL-ONLY.npz` | `8e635334cad323cd85dbbd475405b4ec8a661c81fc35b0c956abcd47dd7ca1d8` |
| `fixture-audit-v1.json` | `63f7817c981ddad636891482680572199762c8eddfae9f83df75b453e468686b` |
| `contract.py` | `49d88cba34417802073da98ea825e3109409c384c1319e062910a8417ea8064a` |
| `driver.py` | `6abdc1c677889cca0365c446259d4f77da13a849197f9df36ef92fec4543aac7` |
| `audit_saved.py` | `d28130ced2a8e67c740696be44e83fe5cbe70804a62a38157d7c93882dbc7383` |

## Remote allowlist and execution boundary

Portable harness files are `driver.py` and `contract.py`. Its fixture subdirectory contains only `manifest.json`, `initialization.npz`, and `inputs.npz`. Keep the oracle, producer, auditors, and tests local. The fixture manifest mentions the local oracle identity, but the oracle bytes are never packaged or uploaded.

The driver requires an actual post-compile admission document with schema `matched-geometric-two-H-compile-admission-v1`. That document binds the selected arm, this fixture, the complete closed compiled-tree inventory, all 1,000 initialized compute images, a maximum low-memory end no greater than 48,128, and the actual received compile receipt and acknowledgement. The outer controller must construct this document from verified evidence; writing its booleans alone does not qualify the build.

Command form:

```text
cs_python driver.py --arm dense|sparse --build BUILD --fixture FIXTURE --output FRESH_CAPTURE --admission ACTUAL_ADMISSION.json --admission-sha256 SHA256
```

Each arm uses exactly one SDK session, two input-only H2D operations, and one external entry. It saves 22 readbacks for dense and 36 for sparse. All 1,000 PEs' CSR arrays and all sparse metadata are read before and after. Full widened wire words are preserved even for u16 transfers.

The local saved-output auditor returns `PASS_LOCAL_RAW_TWO_H_AUDIT_PENDING_OUTER_CUSTODY` only after every raw record, lifecycle counter, static word, input echo, output oracle, and timestamp is checked. Final native acceptance still requires the authenticated source/ELF chain, retrieved runtime receipt, explicit absence of fatal simulator evidence, and exact acknowledgement. The local audit status intentionally does not claim native execution or a performance win.
