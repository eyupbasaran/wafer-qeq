# Gate E-A preregistration amendment 1

Date frozen: 2026-07-21, before any retained timing invocation.

This amendment supersedes only the ordered-f32 scalar-reduction association
and the geometry-specific oracle values in the original Gate E-A
preregistration. The causal arms, rectangles, qualification gates, retained
54-invocation schedule, endpoints, exclusions, and decision rules are
unchanged.

## Trigger and disclosure

The first untimed qualification campaign stopped on its first device
invocation, R1 control, before producing a qualification capture. The device
reported the first replicated stats word as 51 (`0x00000033`), while the
original host oracle expected 52 (`0x00000034`). No retained invocation ran,
and no retained device timing was read or inspected. R2--R6 device solver
outputs remained unobserved when the corrected predictions below were frozen.

The failed campaign root is
`results/m3-geometry-batching-campaign-v1` on the qualification host. It is
retained as negative evidence and must not be relabeled as a completed Gate
E-A campaign.

The superseded ABI SHA-256 was
`70671e06df71c1f90e2ae9278e13e4899703de8204f8538ef440332248928cb0`.
The superseded host-qualification SHA-256 was
`6660478d10640807e574cf38213c26af01f5e4a3072f4008a186c5af0cdb68e3`.

## Root cause

The vendored Cerebras allreduce does not accumulate from a float32 zero in
rank order. For a row reduction, the eastmost PE begins with its own local
value and then receives PE 0, PE 1, ..., PE width-2. For the subsequent column
reduction, the southeast PE begins with its own row partial and then receives
row 0, row 1, ..., row height-2. This behavior is stated and implemented in
`third_party/cerebras_allreduce/pe.csl` by `reduce_last_pe`, `f_send_data`, and
the documented receive sequence.

The original `m1_reference._mesh_sum` instead initialized both reductions
with float32 zero and added indices 0 through n-1. The two expressions are
algebraically equal but not float32-associatively identical. The model defect,
not the device kernel, caused the R1 gate mismatch.

## Corrected predictions frozen before rerun

The corrected last-PE accumulation model predicts:

| ID | Rectangle | Corrected stats `[K,Is,It,Ss,St,Sq,Rs,Rt]` |
|---|---:|---|
| R1 | 3x35 | `[51,50,51,0,0,0,7,8]` |
| R2 | 35x3 | `[51,50,51,0,0,0,7,8]` |
| R3 | 5x21 | `[51,49,51,0,0,0,7,8]` |
| R4 | 21x5 | `[51,50,51,0,0,0,7,8]` |
| R5 | 7x15 | `[51,50,51,0,0,0,7,8]` |
| R6 | 15x7 | `[50,50,50,0,0,0,7,7]` |

The regenerated host-qualification JSON carrying the full corrected metrics,
auxiliary, charge, and chemistry-gate oracles has SHA-256
`a854f2bfa452fddea7162a3917e86b148fdd208c834cd6dc0634dbac00a05d7f`.

## Rerun rule

The failed root is immutable. A rerun must use a fresh result root, recompile
all six geometries, redo both materialization lifecycles, and execute all 18
untimed C/S/B qualification invocations. Retained timing remains forbidden
unless all corrected geometry-specific bitwise oracles and all original
chemistry/provenance gates pass. Any further mismatch requires another
prospective amendment; expected values must not be edited in place after
observing additional device outputs.
