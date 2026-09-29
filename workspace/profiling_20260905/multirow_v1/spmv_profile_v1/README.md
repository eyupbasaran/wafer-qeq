# R3 raw SpMV timing pilot

Status: completed and independently rechecked. Both predeclared overhead gates passed. The result is a bounded simulator profile, not a solver speedup.

## Result

| Image | Whole-solve cycles, repeat 1 | Repeat 2 |
|---|---:|---:|
| Original R3 parent | 988,488 | 988,488 |
| Raw profiler OFF | 988,499 | 988,499 |
| Raw profiler ON | 1,014,751 | 1,014,751 |

OFF differs from the original by 11 cycles (+0.001113%). ON adds 26,252 cycles to OFF (+2.655744%), below the predeclared 5% interpretation limit. The previous cumulative R3 profiler added 19.132360%; that version measured more regions and its detailed attribution remains diagnostic-limited. The current result improves the measurement method. It does not improve uninstrumented solver speed.

Across the 35 physical PEs, the 55 local SpMV calls occupy a mean 292,023.29 cycles per PE. The mean of the PE-local fractions is 28.778088%; the ratio of summed SpMV time to summed PE-local whole time is 28.778092%. Fractions range from 15.365975% to 46.130445%. These similar mean and ratio values are distinct calculations, not interchangeable definitions.

Each PE's 55 calls have the same measured duration, between 2,835 and 8,511 cycles depending on the PE. Rank 23 has the longest local SpMV interval and the largest slot count (196, including its three diagonal slots). Rank 0 finishes the whole solve last and spends 16.796930% of its local time in SpMV. The distinction illustrates why the last-finishing PE's breakdown alone does not identify the causal bottleneck.

Vector distribution is outside the measured local row loop. Neither the remaining 71.22% of mean local time nor whole time minus SpMV can be called communication alone. No R1 local SpMV profile was measured here, so these results cannot isolate the cause of R3's previously measured slowdown versus R1.

## Validation and evidence

Both builds and all four captures completed with exit code zero and no retry. All 22 non-timing fields match the authenticated R3 parent bitwise. Full reference/chemistry checks passed with 46 updates, stats `[46,45,46,0,0,0,6,7]` and scaled KKT backward error `1.837897611639954e-6`, below the unchanged `5e-6` limit. Raw and profile NPZ hashes repeat exactly within each arm; all normalized interval repeats also match.

All 35 PE ELFs per image passed allocated-section fit and nonoverlap checks. The maximum low-address section ends are 38,336 bytes OFF and 37,664 bytes ON. Compiler-generated code and data layout can differ; these values are not stack bounds or a hardware qualification.

The packaged [main analysis](analysis-v1/analysis.json) revalidated 210 retrieved files, archive bytes, command arguments, source/input/build bindings, numerical results, raw clocks and repetition. SHA-256: `3d940f9778c41caada86f697153967150c77a9b4d3d79bd79b98ce3029bcec6e`.

The SDK/solver-free [independent raw-number check](analysis-v1/independent-recheck-v1.json) independently recomputed integer U48 durations, science-array parity, interval bounds, local fractions, repeats and overhead gates. Its 19 in-memory checks passed. It explicitly does not duplicate the main analyzer's chemistry or ELF validation. SHA-256: `3528a40d8e15f44004c1ee50eaa6c21312946cecc6f8959dd8982407785e9e99`.

Evidence archive SHA-256: `ec4a6c387fd76be7378bd11d0eaa912471e31c984026598d736b1d8283a41389`. Retrieval manifest SHA-256: `271a2fab0c75c47d8ce8d7d67fd208bcbaa6c6df74aad48b6cf10710e0da0006`.

The separate [result review](INDEPENDENT_RESULT_REVIEW.md) passes with caveats and reconciles the main and independent analyses. Review SHA-256: `71879592978f60e04dc193af65d11aeb4e74b7e5f16b2239b05a831404ab68be`. A final local check also confirmed all 16 source files frozen by the offline qualification remain unchanged.

## Decision

Use this result to justify a small local-loop implementation comparison, with unchanged arithmetic order, communication and accuracy settings. Two-slot unrolling with a one-slot tail is one candidate; speedup is unproven. The existing kernel already shares matrix-value and column loads across both RHSs. Original R3 ELFs retain no separately identifiable `fused_spmv` symbol or assembly listing, so compiler-level redundancy of source unrolling remains unverified.

Further profiler elaboration is not the immediate priority. The fair official SpMV baseline and genuine larger-system qualification remain necessary for broader research claims. No further campaign is launched by this completed pilot; the VM remains on.

## Design and chronological launch record

The question is how much PE-local time the two-RHS SpMV arithmetic occupies in the existing validated R3 solve. R3 maps 105 rows onto 35 PEs, three consecutive rows per PE. This pilot keeps the matrix, row ownership, full-vector gather, solver policy, chemistry criteria and existing diagnostic traces unchanged.

The previous cumulative profiler added 19.13% whole-solve overhead on R3. This version records only 55 raw SpMV entry/exit pairs and computes durations on the host. Its four simulator captures are OFF, ON, ON, OFF. The full contract is in [PLAN.md](PLAN.md).

The predeclared interpretation limits are 1% absolute OFF/original shift and 5% absolute ON/OFF shift. Scientific validation and exact repeated normalized traces are separate requirements. Passing these limits does not establish zero measurement bias or causality. The validate-data workflow kept those acceptance decisions separate and required an independent recomputation of the reported numbers.

## Scope of a valid result

- The SpMV interval covers local indexed row arithmetic and timestamp-boundary effects. Vector exchange occurs outside this function.
- Local fractions use the same PE's whole-solve duration. They cannot be added across PEs to explain a critical path.
- The remainder includes other arithmetic, collectives, preparation, checks, recording and waiting. It is not a communication-only measurement.
- R3 measurements alone cannot assign the R1-to-R3 slowdown to SpMV.
- This is CHO105 frame-zero simulator evidence. It is not a new solver optimization, hardware measurement, scale study or publication claim.

Original sources, prior campaign evidence and user presentation versions are preserved. All new artifacts belong to this directory or its fresh remote namespace, `/home/ubuntu/qeq-spmv-profile-20260905-v1`.

## Launch checkpoint

All 62 offline tests passed: 10 generator, 19 raw-timing analysis and 33 fake-SDK driver tests. Independent source review passed. Packaged source/data/parent identity and the actual R3 host/chemistry oracle passed locally without SDK import; the preserved full-solve anchor is 988,488 cycles with 46 updates and 26 raw fields.

An initial ad-hoc local preflight omitted the explicit frozen data root and raised FileNotFoundError before loading inputs. The corrected read-only command supplied the same `parent_qualification/probe_qualification` root already used in the reviewed driver and analyzer. No package source changed and no remote attempt was consumed by this local command.

The exclusive deployment returned success with worker PID 15933. Package: 666 manifest-bound files, 13,093,905 archive bytes. Archive SHA-256: `c90d9644d1fe57afc6165aa61a5cb3c1fd304e12f57bde7bab8dbea74ac04261`. Manifest SHA-256: `e91df5db3ae4d6a77dbc30ec88907d884b40a5b0a978a140ac20041b43c5562f`.
