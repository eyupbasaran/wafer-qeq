# Tiny paired device SpMV passed

2026-09-09. The twelve-row paired CSR matrix-vector multiply compiled and
completed in the SDK simulator on four PEs. Each PE owns three rows. One
top-level compile and one simulator session were used, without timeout or
retry. The preceding transport-only v1 and all older versions were preserved.

## What is new

The PE code now loads the CSR matrix and performs arithmetic for both RHS
vectors. It computes owned-column contributions before traffic, then remote
contributions after the staged halo exchange. It returns their FP32 sum and a
diagnostic sum in original CSR order. Each CSR entry uses separate multiply
and add instructions on two memory-DSD lanes, one lane per RHS.

The communication schedule is unchanged: four serialized source phases per
epoch, three epochs, thirty peer messages total. Computation and communication
are not overlapped in this version. The program uses the installed SDK message
passing library and the preserved Cerebras allreduce implementation.

## Results

| Device arithmetic output | Scalar results | FP32 bit mismatches | FP64 bound violations |
|---|---:|---:|---:|
| Owned-column contribution | 72 | 0 | 0 |
| Remote-column contribution | 72 | 0 | 0 |
| Sum of the two contributions | 72 | 0 | 0 |
| Original CSR-order sum | 72 | 0 | 0 |

All 288 scalar outputs match their predeclared, order-specific FP32 references.
Each also satisfies a cancellation-aware absolute bound against an FP64
reference. The references and bounds were generated before launch using exact
rational products of the stored FP32 coefficients and inputs; acceptance was
not relaxed after observing device output.

An independent audit of the actual readback rebuilt all expected outputs from
a separately specified dense graph and an exact-rational binary32 rounder,
without calling the runtime driver's validator. All thirteen arrays / 1,772
words matched, including all 288 arithmetic results and their FP64 bounds.

The split and original-order results differ in exactly one scalar, as predicted
before launch: owner1, epoch3, local row1, RHS-t. The difference is one FP32 ULP,
2.384185791015625e-7. This is expected rounding-order behavior, not a new
scientific finding or an accuracy improvement.

Per-epoch matrix-entry counts, counting each entry once for the RHS pair:

| Owner | Owned | Remote | Full |
|---|---:|---:|---:|
| 0 | 5 | 9 | 14 |
| 1 | 5 | 6 | 11 |
| 2 | 5 | 9 | 14 |
| 3 | 5 | 6 | 11 |

The eight original transport-output arrays are bit-identical to the preceding
successful simulator run: 1,448 words, zero differences. New arithmetic and
entry-count outputs bring the complete readback to thirteen arrays / 1,772
32-bit words. All fifty returned files and ten packaged files passed hash
verification. The duplicate bind-mount warning was preserved; both processes
exited zero and all output checks passed.

Four compute-kernel ELF static section endpoints range from16,400 to16,704
bytes. Text ranges from12,456 to12,744 bytes. This describes the small diagnostic
program; it is neither a general stack bound nor a water3000 solver fit result.
Default simulator logs were preserved without analyzing performance timings.

## Interpretation and next step

The implementation now demonstrates paired device SpMV using owned and halo
values, rather than performing all arithmetic on the host after transport.
This removes a small but necessary correctness uncertainty before larger work.

There is still no measured speedup, scalable communication schedule, PCG solve,
water3000 device result or publishable contribution. Paired SpMV, CSR splitting
and separate local/remote accumulation are established implementation ideas.
The current source-serialized schedule would introduce too many global stages
at one thousand owners.

Next: implement a bounded concurrent peer schedule and qualify progress,
buffer reuse and numerical equivalence. Retain this staged implementation as a
correctness reference. Only after that should we compile the exact water3000
layout, check complete-program memory and compare performance under a shared
matrix, ownership and numerical contract.

## Evidence

- `device-evidence-v1/operation.json`: one successful compile/session.
- `device-evidence-v1/runtime-output/raw.npz`: all thirteen actual output arrays.
- `device-evidence-v1/runtime-output/result.json`: forty-one checks passed.
- `device-evidence-v1/memory.json`: four static ELF inventories.
- `transport-recheck-v1/result.json`: unchanged transport and file identities.
- `review/actual-recheck-v1/result.json`: independent actual-output audit.
- `host/numerical-tests-v1/result.json`: ten local numerical-fixture tests.
- `review/evidence-v4/result.json`: thirteen independent validator/source tests
  using an independently coded dense graph and exact binary32 rounder; these
  are host tests, not additional device executions.

Fixture SHA-256:
`88955cfd9a9ef0f88491ccddddf06daa555c70706b42c908121b8d08348129db`.
Package SHA-256:
`9cc6cd932ef694017ada328c2a82a00a79378cabf4dd2f95c9f010b3432477e7`.
Raw readback SHA-256:
`5599ea6e7fe9360fd76b90cb50d78fb71a414d62e6adccd92af8dab0746163f3`.

The bounded remote operation is finished. No further remote work was launched.
The VM can be stopped if no other work needs it; the next compiler/simulator
experiment will require it again.
