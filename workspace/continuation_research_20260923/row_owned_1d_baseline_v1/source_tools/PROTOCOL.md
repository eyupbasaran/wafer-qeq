# Complete-row replicated-vector baseline, source-only

This is a missing comparison baseline, not a new algorithm. No compiler, simulator or native numerical result is implied by source generation.

## Fixed input and ownership

The source uses the retained frame997 represented FP32 matrix and seed0 symmetric permutation. The 40-by-25 rectangle has 1,000 owners. Owner `40*y+x` stores three consecutive rows in permuted coordinates. Each PE has padded resident CSR arrays with 1,310 values, 1,310 uint16 column indices and four uint32 offsets. The original 1,259,670 coefficient words and their coordinates must round-trip exactly. Inactive padding is zero. No matrix upload is part of the prospective operation.

The standalone ABI permits one cold `start`, with `run_config=[1,0]`. Host input contains three FP32 words per PE. A 3,000-word in-place SDK SUM allreduce assembles the complete input on every PE: each lane has exactly one owning PE and zeros elsewhere. Both signs of input zero are explicitly represented as positive zero in the replicated vector. Finite normal values and zero are supported; non-finite values, subnormal values and non-finite/subnormal arithmetic intermediates reject the operation.

## Arithmetic

Each PE evaluates its three complete CSR rows in increasing permuted-column order. Scalar Neumaier compensation accumulates separately rounded FP32 products. Explicit synchronous `@fmuls` and `@fadds` instructions use scalar-size memory DSDs and DSR2; the collective uses DSR1. The arithmetic runs only after the gather callback and finishes before the DONE allreduce. No native compilation/lowering or numerical acceptance is established by these source checks. The arithmetic helpers must be inspected in the actual compiled candidate before a numerical claim.

The row-level association differs from the existing 2D operator. A numerical comparison must use the same represented matrix/input and unchanged independent acceptance criteria; bit identity with the 2D operator is not an expectation.

## Collective lifecycle and retained evidence

PRECHECK MAX validates epoch, mode and local input/matrix errors. READY SUM checks all 1,000 participants and the common error count. Success enters the vector gather; a common precheck/ready failure enters DONE without gathering. Every PE that completes the gather enters DONE even after a local numerical error. DONE records the global error count, completes local counters and releases the host command stream once.

Prospective readback should retain all 12 exported arrays, including all 3,000 gathered words per PE, input/output, protocol status, collective results, timestamps and resident CSR arrays. Compare gathered words against the canonicalized global input on every PE. The source checks only its own three gathered lanes; host readback must provide the complete check. Read back all matrix words against the initializer archive to establish zero matrix H2D and preserved coefficients. Poison input/output where compatible with the ABI before launch and retain raw readbacks.

Status fields, in order: started, completed, local errors, phase, epoch, mode, PRECHECK callbacks, READY callbacks, GATHER callbacks, completed rows, processed terms, DONE callbacks, root start timestamp count, root end timestamp count, owned input echoes, ABI=1. A successful one-call result requires counters `[1,1,0,5,1,0,1,1,1,3,local_nnz,1,root,root,3,1]`. PRECHECK results are `[1,0,0]`; READY and DONE results are `[1000,1000,0]`. Exactly the bottom-right root owns timestamps.

## Timing and memory limitations

The root records its start immediately before READY broadcast and its end immediately before DONE broadcast. This interval includes READY broadcast, vector zero-fill, SUM gather, the complete-row dots, local validation and the DONE reduction. It excludes PRECHECK and the final DONE broadcast/callback. It is not a pure dot-product or communication measure and must not be directly compared to another implementation with different boundaries.

Chosen CSR-plus-replicated-vector payload is 19,876 bytes per PE. All exported arrays total 20,020 bytes. Neither is a complete compiled footprint: unexported state, collective descriptors/state, memcpy/runtime, code/constants, alignment, stack/peak usage and the 1,024-byte safety reserve remain to be checked. The source initializer manifest authenticates three resident CSR arrays per PE; it does not itself validate any ELF. A future gate must parse all 1,000 ELFs and compare the declared initialized words to the archive, in addition to linked-memory limits.

## Local preparation

Run `test_source.py` through the bounded local runner into fresh `tests-v1`, then `prepare.py --output .../candidate-v1` through the same runner with a fresh capture. Preparation is no-clobber and requires passing pre-generation tests. The generated manifest records every source identity, fixed input hashes, array/initializer artifacts and explicit absence of compiled-fit, native, accuracy, performance or novelty claims.
