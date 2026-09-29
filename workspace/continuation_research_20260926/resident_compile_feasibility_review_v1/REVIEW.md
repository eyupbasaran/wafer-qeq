# Dense resident full-QEq compile feasibility

Date: 2026-09-26. Independent local source/evidence review. No compiler, SDK, simulator, SSH, or scientific computation was invoked for this review. Existing source and evidence were not changed.

## Decision

**GO for the root's independent dense source review and one bounded compile-only static-fit probe of unchanged `resident_integration_v1/candidate-v2/dense`.** I found no source-level blocker that makes that probe pointless. Reusing the unchanged `experiment_control_v2` compile-only controller is appropriate: its source closure, matrix-source coverage, exact 40-by-25 geometry, one compiler invocation, deadline, and zero-runtime constraints apply to this candidate. Its operation label is a generic static-memory result, not full-solver admission.

**NO-GO for a resident runtime or any convergence/performance claim on the present evidence.** A successful compile must first receive an ABI27-specific compiled-initializer/source/admission review and an actual native custody path. The existing two-H runtime controller must not be used for this solver. These are postcompile runtime blockers, not reasons to reject the compile-only step.

The scientific purpose is concrete: test whether the full cold 3,000-row QEq solver can be integrated within linked PE memory. The later scientific endpoint is a complete independently accepted charge solution. This is more relevant to the missing end-to-end result than another fixed-vector H benchmark. Compilation itself remains engineering progress, not a publishable result.

## What this candidate actually solves

- Full retained frame997 represented H32: 3,000 unknowns on 1,000 PEs, geometric 40-by-25 ownership, three whole rows per PE, CSR capacity 1,327.
- The sole method-input upload contains each owner's three electronegativities and three positive Jacobi weights. The input composer requires bit-identical B and w and round-trips the geometric permutation. No saved q48/q55 iterate or reference solution is uploaded. The source initializes q to zero.
- The resident P2 constrained-PCG controller performs dynamic Hp and Hq applications. It projects the residual/search direction and uses the weighted constrained Jacobi operation. Fresh explicit-residual checkpoints occur every 16 updates, at a recursive-residual candidate, and at the update cap; a rejected checkpoint restarts the recurrence.
- The limits are 200 updates, 400 H applications, and 8,192 scalar SUM calls. These limits are not expected convergence counts or simulator-time predictions.
- Online candidate acceptance requires projected residual at most 5e-7 and scaled neutrality at most 2^-24. The independent endpoint additionally requires residual at most 1e-6, maximum absolute charge error at most 1e-6, and the same neutrality threshold. Reason 1 plus the independent pass is required; cap, error, and zero-RHS exits cannot become accepted convergence through a complete readback.
- The auditor replays the first Hp from the captured actual first p and the final Hq from the actual final q. This is a useful endpoint/source check, not independent replay of every intermediate recurrence or H application.

## Relationship to today's result

The accepted fixed-two-use experiment has dense root time 792,997 cycles and sparse 887,739 cycles: sparse is 11.9473% slower. Sparse's compiled compute-memory endpoint is also larger in that experiment. Dense is therefore the sensible first resident integration baseline. This observation does not establish which implementation wins for a complete solve or justify compiling both full solvers now.

**This retained resident candidate still uses the old checked natural operator.** Its generator takes `operator_source_v1/natural_arithmetic_preview_v1/candidate-v1`, whose dense manifest hash is `4a88750646916e07756b5fc5cee586e79716b808fb0f21a849ff20730504abc1`. It performs the static CSR validity scan during cold setup; each dense H still poisons the replicated vector, gathers it, checks it, and uses scalar Neumaier row accumulation. It has not silently acquired the new prevalidated-static policy.

The old/new accepted dense operator evidence attributes the 84,806-cycle difference entirely to startup; steady H clocks match. Keeping the retained checked policy is reasonable for this first compile-only integration baseline. It must be named accurately. Any later port to the prevalidated policy should be a separately frozen source and tested protocol, and any causal runtime comparison must match the policy.

## Source findings and limitations

I read the protocol, generator, bridge, dense kernel, input preparation/tests, source tests, endpoint audit/tests, raw audit, and portable runtime contract/driver/tests. The generator checks unchanged transport bodies and unchanged recurrence methods except the explicit bridge replacements. The retained source-level and synthetic tests provide useful regression coverage; I did not rerun them in this read-only task. They are not native solver evidence.

No definite fatal source defect was found. The bridge gives setup, dynamic H, and solver scalar collectives distinct ownership. The dense exchange retires both asynchronous streams before advancing its stage and before row/solver DSR reuse. It preserves cumulative lifecycle/error counters while clearing per-H fields. The only external completion is the terminal solver consensus.

Important remaining limitations:

1. The fixed-two-input H results do not qualify arbitrary PCG-generated p/q vectors, division, square root, recurrence stability, long-run phase reuse, or convergence. The source uses ordinary CSL division and math square root in the solver; only native endpoint evidence can settle this integration.
2. The portable driver and raw auditor deliberately do not establish actual native provenance or source-to-ELF admission. An outer ABI27 audit must join actual compile receipt and ACK, the closed compiled tree, all 1,000 owners' CSR initialized bytes and owner identity, source/ABI/protocol, and actual runtime receipt and ACK.
3. Runtime static readback covers fixed prefixes, not the full matrix/metadata arrays. Full runtime CSR persistence is explicitly false. Compiled initializer proof must not be relabelled full runtime persistence or physical-placement proof.
4. Terminal local clocks preserve setup and the last H, not every H history. The common root clock includes cold setup through terminal consensus; `pilot_time` starts after setup and ends after the final broadcast. They are different intervals. The current endpoint auditor's separate positive-duration checks do not constitute an explicit common-clock interleaving proof. Harden that before a timing claim.
5. The source's root progress printing is instrumented simulator work. Neither this candidate nor prior instrumented runs establishes physical-WSE performance or an uninstrumented solver speedup.

## What prior evidence says about feasibility

| Retained build/run | Direct observation | Relevance |
|---|---|---|
| Earlier SDK2D resident compensated ABI4 | Link failure after 914.712 s; only owner0 ELF retained, low end 47,872 B; no runtime | Resident controller code growth is a real risk. One retained image cannot quantify missing owners' overflow. |
| Earlier row-owned1D full P2 solver | All 1,000 CSR images compiled; maximum static end 43,008 B | A full resident controller is not intrinsically impossible on this problem. Different source/mapping cannot prove current fit. |
| More directly related strict-full-progress source | Actual compiled status reports all 1,000 images, static end 46,048 B, full initialized CSR pass; compile wall 639.9276 s | Confirms a related full controller fits. Current gather, ownership, capacity, and code layout still require their own linked inspection. |
| That strict full solver's runtime | Operationally stopped at 2,068.1106 s, exit -9, two completed updates and third H launch; no terminal endpoint | Does not prove numerical nonconvergence. It does show that a full simulator trajectory can be expensive. |

The current old-checked dense standalone operator's compute end is 34,592 B. Adding a previous controller's byte growth is not a valid static-fit proof: inlining, alignment, callback layout, and compiler allocation can change. The proposed compile is the direct way to answer that question. A 1,024-byte static reserve is a screening rule, not a dynamic stack or complete-solver safety proof.

## Compile-only preflight versus runtime admission

The unchanged compile controller accepts a closed source tree with all 1,000 matrix source files and exact geometry; the remote command compiles `layout.csl` once with `--params=pcols:40,prows:25`, no input upload and no scientific entry. It checks low-address section/load extents at most 48,128 B and records the compiled inventory. Its current image-count gate permits 1..1,000 stored compute images. Consequently, a generic `PASS_COMPILED_OPERATOR_STATIC_MEMORY_ONLY` cannot by itself certify all-owner ABI27 initializers. Preserve that limitation and perform the exact all-owner audit locally after retrieval.

The compile-only controller has a strict 1,680-second deadline reservation and 1,200-second compiler cap. A launch must satisfy that reservation after the sole SDK runtime has completed, been retrieved, and been acknowledged. A timeout/failure is a recorded outcome, not permission to retry. If the deadline cannot accommodate the full reservation, keep the candidate local.

Suggested next decision sequence: source review -> bounded dense compile -> actual custody/static/initializer admission -> decide whether a separately budgeted full-solve runtime is justified. Do not interpret the first three steps as an accepted full solve or promise completion tonight.

## Reviewed identity anchors

All paths below are relative to `continuation_research_20260926`.

| File | SHA-256 |
|---|---|
| `resident_integration_v1/candidate-v2/dense/manifest.json` | `885fe7371ac39b627291964b5394a04ba851fc425fe98e7e962b6c5e39b1e609` |
| `resident_integration_v1/candidate-v2/dense/source/kernel.csl` (44,817 bytes) | `2122d693e49bcf56cebed6cbc757fe8780bd1b6e56587e6dd861b480bfbbcb4f` |
| `resident_integration_v1/derive.py` | `8a9b8d44906985a7816783d682d91fea84099e5418a88c6ecf24a08129015aae` |
| `resident_integration_v1/bridge.csl` | `812ae554ceb8462674f57a8fbc51a2c629f8f001f94fc4c87b4ebb84b33060dc` |
| `resident_integration_v1/PROTOCOL.md` | `a0ea637e788b5e93cefca3283aabe5f9f0999234b3caa7bb8a9665d50c20f950` |
| `resident_integration_v1/endpoint_audit.py` | `4c4f9973723de37364b630cfbc4f2277c0ee2ee5d549ecae75bdc93d702c9e13` |
| `resident_integration_v1/raw_audit.py` | `254f3eb2bb497b8d3ef2c907241f32e8e7af6471ee575e2f55d2b762d6234e76` |
| `resident_integration_v1/portable-v1/driver.py` | `a9815d1d09a761d5224d9b60f1e805085d20b55cb757d43cf61f11de9e61c67a` |
| `experiment_control_v2/control.py` | `0e6f1dc2579953200d6d3786215b8f554e5670d703af260aa22c0fb347fcb6c0` |
| `experiment_control_v2/remote_compile.py` | `c23a577ad702e1fe783ac156cb1a1d9f2fa46842308d60a994aa384161844386` |

Further retained evidence read: `resident_integration_v1/tests-v2/result.json`, `endpoint-tests-v2/result.json`, `runtime-tests-v1/result.json`; `prevalidated_executor_v1/native_audit/NEW_PAIR_READOUT.md`; and September23 `resident_compensated_probe_v1/LINK_MEMORY_DIAGNOSIS.md`, `row_owned_1d_baseline_v1/FULL_COMPILE_RESULT.md`, `strict_full_progress_compile_v1/attempt-v1/retrieved/{operation.json,logs/compile.status.json}`, `strict_full_progress_early_stop_v2/OUTCOME.md`.
