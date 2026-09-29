# Matched ordinary one-call control: local source ready

Derived from the exact frozen compensated candidate described in
`../compensated_spmv_candidate_v1/MATCHED_BASELINE_PLAN.md`. No compiler, SDK,
simulator, VM or native runtime operation was performed.

Exactly `hypersparse_spmv/pe.csl` differs from the compensated source tree.
The other 1,008 source files, including `kernel.csl` and all 1,000 matrix
initializers, are byte-identical. Against the original pre-compensation tree,
the two changed files remain `pe.csl` and `kernel.csl`; the original source
inventory and manifest identity are retained for existing compile adapters.

The baseline keeps both explicit FP32 product expressions, the common
duplicate-completion guard, epoch1/mode0 admission, constant native mode,
error-only serial-carry entry, all routes/callbacks, status fields and timestamp
boundaries. It removes only the compensation helpers, correction arrays,
compensated accumulation/finalization and correction resets. The ordinary
north/south merge and three owner-addition sites use their original additions.

The declared compensation-state removal is 972 bytes per PE. Compiled code,
alignment, stack use and memory fit are still unmeasured. Explicit source
temporaries do not certify optimizer fusion/reassociation. This control enables
a matched emitted-implementation comparison, not an isolated instruction-cost
claim or a completed numerical qualification.

Eleven transformation tests passed, followed by one bounded local derivation
and five generated-tree tests. Those tests rehashed the complete inventories,
checked all matrix initializer bytes and both reference diffs, and verified
common guards, reset order, transport callbacks and timestamp/export structure.
All local children returned zero and are known terminated. No failed attempt
or previous source/result was removed.

## Identities

- Compensated parent manifest:
  `e6007810ac7954271b0271b48158315fbec6bda843fadb954386849a8e76f5f7`.
- New `candidate-v1/manifest.json`:
  `14756e8237099890ecd78241b5acf25587ad8c1799c75640751f6b9245f51b3b`.
- `candidate-v1/matched-changes.diff`, compensated to ordinary:
  `01df4eebd13b622d5999a5433d8acc19718bf0804451379f623c15144c60f48f`.
- `candidate-v1/changes.diff`, original to ordinary:
  `afb5a609d64d50be8888a43217b6070aff6814d19b21664a8864588ce5a10c01`.
- New `candidate-v1/source/hypersparse_spmv/pe.csl`:
  `b2fc1b9873a9d000e6ae396a464b51e57d3b62fbf8f76de5d56b297071fbcf19`.
- Frozen `derive.py`:
  `5737d58426b51bfb06fde4d7fbe2c477f0fb7977a0682a61d3a331604eda2fbf`.

## Admission boundary

This is source readiness only. A separately controlled compile must still pass
the complete ELF/initializer/memory checks before runtime. A matched q55 run
must retain the compensated arm's input bits, host operations, root-clock
boundaries and custody/numerical audit. An ordinary accuracy-screen failure
remains a valid result; protocol/input/clock/custody failure invalidates a cost
comparison. There is no repeated-call, 50x30 resident-solver, full-QEq or physical
hardware claim.
