# Native192 compensated arithmetic: independent integration review

This review covers the preserved row-owned native input contract, the prospective compensated derivative, and the new fixed offline input qualification. It does not qualify the new executable, a full QEq solve, or a performance improvement. No SSH, compiler, simulator, or solver was invoked by this reviewer.

## Input qualification completed

The single bounded local construction passed in 0.6239421 seconds elapsed and 0.546875 seconds process CPU, including imports and return. Its outer receipt is `../host/build-run-v1/result.json`. There was one child and no retry.

| Artifact | SHA-256 |
|---|---|
| `../host/build_fixture.py` | `1e3a3f3b414ec6690f154f68afea60207d93e7edbbad7338d47d0e06de473c29` |
| `../host/evidence-v1/manifest.json` | `09aecea930efa714498ee051c46143e768b63abf1e92cbde154081f559fc3f47` |
| `../host/evidence-v1/arrays.npz` (96,034 bytes) | `9a1ba08d3076c099774994467beb814ed9c7b08c318a9ebd5845805d6ee01d18` |

The builder independently decodes the native compressed column buffers into all 7,180 unique matrix coordinates and compares their coefficient bits with the authenticated initial-water principal192 matrix. It copies all nine matrix input arrays without changes. The existing s/t input and exact dyadic reference arrays remain unchanged. The third vector is the first192 FP32 entries of the accepted R1_1000 pairwise `last_q`, exactly equal to its saved final checkpoint at step59. There is no scaling or selection by the new arithmetic result. This vector is an arithmetic control; pairing it with an earlier principal submatrix does not define a physical192-atom QEq system.

The bundle contains25 arrays. Besides the unchanged matrix and native ownership maps, `global_rhs_bits` and the exact reference fields have shape192×3, ordered s/t/q. `input_x_s`, `input_x_t`, and `input_x_q` have shape8×8×3. Canonical `source_rows`, `source_columns`, and `source_value_bits` each contain7,180 words for independent stage replay. There is deliberately no universal `bound64` field.

## Floating-point domain and acceptance

All active input words are finite normal values or zero. The smallest common exact-product grid exponent across rows and the three vectors is−92. Any finite rounded binary32 multiplication result and subsequent rounded add/subtract on this grid remain on a grid no finer than2^-92. Thus nonzero intermediate values cannot be subnormal, conditional on the reviewed program using the stated operations. Signed zero must still be checked by bitwise replay.

A separate conservative magnitude argument covers overflow. One Neumaier update takes an upper bound M for the absolute sum, correction, and new term to at most8M, including each intermediate. For at most24 local updates per direction, four merge inputs, eight owner updates, and two final sum-plus-correction additions, the bound is

`9 * 8^36 * (1 + 2^-24) * sum_j |H32_ij x32_j|`.

Its largest value on the fixed inputs is8.754208321036372e35, below the largest finite FP32 value3.4028234663852886e38. This is intentionally loose, and depends on confirming those operation counts in the new source. It is a range argument, not an output-error bound or a certificate for charge accuracy.

The old gamma34 applies to the old ordinary summation depth. It must not silently become a compensated-mode acceptance criterion. The new gate should authenticate and replay the local directional states, four-input merge, finalized partial values, and recorded owner arrival order with an independent binary32 model. It should report exact dyadic Hx errors for every fixed input. Compensation is allowed to have the same error or a larger error on an input. All modes need complete finite outputs and protocol checks.

## Ownership, wire ABI, and resources

The native grid is8×8 with3 output rows per PE. Row-owner(x,y),lane owns global index24y+3x+lane. Native input layout instead requires24x+3y+lane. The existing device transpose sends the immutable three-value row input from(x,y) to(y,x); eight diagonal PEs copy locally. There are56 packets containing168 values, plus one tag per packet. The host must never upload `x_tx_buf` directly for this row-owned gate.

The nine native matrix arrays are the FP32 value buffer and eight16-bit index/count buffers. Native16 transfers use32-bit host staging and compare only their low16 bits. New configuration, source tags, row input bits, and replay logs are true32-bit words and require full-word comparisons. Host wire order remains Fortran/column-major, with explicit height×width×extent shapes.

Existing resource ownership is tight:

| Component | Resources retained |
|---|---|
| Native hypersparse kernel | input queues4–7; output queues2–5; tasks10–20,24–26; colors1–6 |
| Common allreduce wrapper | input3/output6; tasks8,9,22,23; color7 |
| Message passing transpose | input2/output7; bank14, colors14–18 |
| memcpy/system | input/output0–1; tasks21,27–30; colors20–23 |

Task21 is occupied by memcpy. Task IDs0–7 are not spare ordinary local tasks. The already-qualified sequential task22 dispatcher consumes a message-passing callback only when the allreduce state is DONE and the wrapper is explicitly armed for a transpose payload. DSR reuse must remain sequential across message passing, wrapper reductions, and native arithmetic. The new arithmetic/logging implementation should not allocate new fabric resources.

The INIT collective after every `mp.init()` must remain before any transpose traffic. Both transpose phases drain their expected physical packets even after a data error. A uniform collective gate precedes native entry. The expanded run configuration must validate all mode fields, propagate mismatches through READY, and avoid a per-PE early return that strands peers.

## Launch and evidence constraints

The preserved launcher had a2026-09-10 05:00UTC hard deadline. It cannot be reused unchanged. The new namespace, source pins, manifest, run configuration extent, ten-call sequence, expected output count, status, and final deadline gate must be frozen before a new launch.

The preserved SDK is2.10.0. Its image is `sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif`, SHA-256 `4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a`; `cs_python` SHA-256 is `62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6`. The qualified frontend path is `/cb/toolchains/cslang/rel-sdk-2.10.0/202604012315-1813-1394a6ea/bin/cslc`. Reuse the recorded compile layout and flags, including15×10 fabric and offset4,1, rather than inventing a message-passing flag.

Retain the one-session lifecycle, `suppress_simfab_trace=True`, per-command process-group timeout/reap checks, and failure captures. A constructor-end receipt belongs inside the cleanup-protected scope. Same-operation free-memory/disk checks remain necessary; the earlier VM snapshot is not a current resource guarantee. Output logs need fixed bounds and reset rules; guards must precede any indexed write. Hash and capture all required regular files without following symlinks or reading special files.

Every stored ELF requires a fresh static-section check. The prior result had78 pre-runtime images and three additional SDK-generated images afterward; these are different inventory stages. Neither static-section bounds nor the declared log-array subtotal certify stack usage or peak memory. Existing code fit does not establish fit after compensation and replay buffers are added.

The measured interval includes reset, input transpose, INIT/phase collectives, the instrumented native body, and completion. Comparisons between the ordinary and compensated arms include their fixed observation overhead. They do not isolate communication, certify full-solver runtime, or show hardware performance.

## Final local source gate

The final driver, runner, and launcher were read completely. No blocking defect was found in those versions. `orchestration-v1/result.json` records successful AST/code-object checks for all five Python files and the generated bootstrap, fixed ten-call geometry/deadline checks, and seven independent fake-process cases: ordinary completion, no-start deadline, timeout, simulator-log limit, trace limit, census exception, and a process group that outlives its leader. The tests invoked no real SDK, network, or scientific process. The outer test receipt is `orchestration-run-v1/result.json`: one child, 0.3490184 seconds elapsed, 0.328125 seconds CPU, no retry.

| Final orchestration source | SHA-256 |
|---|---|
| `../simulator_driver.py` | `5236faad1aa43a35e41320add6db716f350d234ec77b3dd1cf81f7ecd3e762e6` |
| `../remote_runner.py` | `9a2e5ddd39986585b45e2036ef20b9729fc4b8be8d037aed5a6e5e2492d0b073` |
| `../launch_tiny.py` | `c2fa9311b442569d9b5a5f0ce5ea8ad3f5cd548decee8b682ad3fb2a3c8e9f69` |

Both deadline constants are15:00UTC on2026-09-10. The local clock check at12:51:57UTC left more than the launcher's required1,000-second margin. The final separate launch-gate record still belongs to the parent before launch.

The arithmetic reviewer confirmed the24/4/8 stage bounds against the new source. A concrete saved-replay schema defect was caught before launch: owner finalization status7 counts one completed finalization event, not three output rows. The independent replay was corrected to expect1 and its added three-row synthetic case rejects3. This was an auditor ABI correction; no device source or scientific input was changed.
