# Concurrent-enabled tiny paired SpMV passed

10 September 2026, 00:24 Istanbul. One compile and one simulator session
completed successfully on the existing VM, without timeout or retry.

The four-phase bit-cut schedule enables multiple sending PEs in two phases.
Each sink drains packets from either eligible source while preserving the
original matrix, vector inputs, CSR arithmetic and numerical references.

## Actual evidence

- All186 runtime checks passed.
- All16 returned arrays,3,020 words/12,080 bytes, passed independent review.
- The original13 arrays,1,772 words, are bit-identical to the previous verified
  paired-SpMV run and match independently reconstructed expectations.
- All288 arithmetic outputs match the predeclared FP32 bit patterns and
  cancellation-aware FP64 error bounds. One previously predicted split-versus-
  original-order ULP difference remains unchanged.
- All49 retrieved-file hashes and all9 packaged-file identities were verified.
- Four independently parsed ELF static section endpoints range from19,232 to
  19,568 bytes. This excludes an unproven stack bound and does not establish
  full-water memory fit.

Across all three epochs, phase0 sinks received sources[0,2], phase1 sinks
received[1,3], phase2 received[0], and phase3 received[2]. Alternative eligible
arrival orders pass host tests but were not observed in this device run.
One two-entry packet and nine three-entry packets occur per epoch; one-entry
device traffic remains untested. The program delivered29 paired imported
values per epoch,87 across all three epochs, in30 total messages.

## Critical assessment

This removes a correctness uncertainty in multi-source-eligible transport.
The source-serialized reference remains preserved. Neither successful outputs
nor phase counters prove simultaneous payload movement in device cycles.
No speed comparison, full PCG solve, chemical accuracy improvement, physical
hardware measurement, or publishable novelty follows from this test.

The current implementation is still four-owner-specific and diagnostic-heavy.
The next useful experiment is a compact generic backend on a fixed192-row
principal source-matrix slice with64 owners. That slice is an algebraic
implementation diagnostic, not a separate physical QEq system. Full3000-row
execution and complete verified solves remain later gates.

## Evidence locations

- device-evidence-v1/operation.json and logs/*status.json
- device-evidence-v1/runtime-output/raw.npz and result.json
- review/actual-evidence-v1/result.json: independent actual-output audit
- review/local-evidence-v3/result.json:13 independent driver tests
- host/tests-v1/result.json:14 schedule tests
- orchestration-tests-v1/result.json:5 deadline/launch checks

Raw SHA-256:
d84737f9461862bac25a6a45f3a7995b78d70f6abec15719514185ea0c75c2cc.
Package SHA-256:
b39512a9dfd30b8f17d7ddc0c0db8db8253f39dc93be76063fa159e8ac20ef51.
