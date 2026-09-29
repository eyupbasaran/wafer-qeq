# Existing 3,000-row dense-exchange full solver: future launch checklist

**Status: preserved build and local audit components exist; native launch admission is incomplete.** No new candidate or recompile is currently needed. A longer explicitly authorized operation can test this exact full cold solver once the missing custody/supervision pieces below are closed. Convergence, dynamic liveness and completion within that window are not established.

“Dense” identifies the vector-exchange method. The matrix remains the original sparse 3,000-row frame-997 H32 with 1,259,670 nonzeros, geometrically reordered onto 40x25 PEs with three rows per PE. This is not the SDK-derived program that failed memory.

## Frozen executable and input identities

Paths below are relative to the workspace, `C:/Users/eyupa/Documents/Cerebras 2`.

| Item | Existing artifact / identity |
|---|---|
| Source | `continuation_research_20260926/resident_integration_v1/candidate-v2/dense/source`; 1,004 files, 54,178,639 bytes |
| Source manifest | Same candidate's `manifest.json`: `885fe7371ac39b627291964b5394a04ba851fc425fe98e7e962b6c5e39b1e609` |
| Exact kernel | `source/kernel.csl`, 44,817 bytes: `2122d693e49bcf56cebed6cbc757fe8780bd1b6e56587e6dd861b480bfbbcb4f` |
| Compiled tree | `continuation_research_20260926/resident_integration_v1/dense_compile_v1/retrieval-v1/retrieved/build`; 1,018 files, 111,182,659 bytes |
| Compile receipt | `02960bda7f5b4b86fabb5898da66182d686a88443fe860bc96def394a616074b` |
| Actual preserved ACK result | Compile root's `acknowledgement-v1/result.json`, SHA `2a04a2cdf842db32a1e4c22302f7c65c15238268444a77a1121ad88c11636675` |
| All-owner static proof | `continuation_research_20260926/resident_compile_static_audit_v1/result-v1/result.json`, SHA `11e8fe754d99d9d643c7102e18a528019f226e9dcc01a626db76a43cb4cb8d86` |
| Portable runtime | `continuation_research_20260926/resident_integration_v1/portable-v1`; driver SHA `a9815d1d09a761d5224d9b60f1e805085d20b55cb757d43cf61f11de9e61c67a`; contract SHA `f5aba2116596a62ee894c361046ca4ecfd91ea0dbac358a503d1d99c85ce38b6` |
| Cold input | Portable `fixture/inputs.npz`, 1,252 bytes, SHA `d292c85633b69cad6bde9135f4ad0cd8f391fe95896adba9fc10b16fca11d38a` |
| Input manifest | Portable `fixture/manifest.json`, SHA `412e64fd6b71437bb7fbcd1205b88e5b648881b427cc0bf5e7ebb59c952f430d` |
| Matrix/permutation fixture | Portable `fixture/initialization.npz`, 6,549,196 bytes, SHA `a5dcd623cff8c0e24969ea3aac0018ee5eb82a41ce7d8e3ad39f377c5d72da8b` |

The existing compile used SDK 2.10.0, `--arch=wse3`, pcols=40/prows=25, fabric 47x27, offsets 4,1, one memcpy channel and zero east/west buffer widths. This is a simulator artifact; the architecture flag does not mean physical hardware execution. Do not recompile merely to refresh its date.

ABI27 exports 20 arrays plus the `start` function. H purpose is logical mode 0 for Hp and 1 for Hq, with checked natural-CSL Neumaier used for both. This differs from the later SDK physical-mode dispatch and must not inherit its status grammar. Only chi[3]/B[3] are uploaded; q and p are initialized to zero internally. The fixed limits are 200 updates, 400 H calls and 8,192 solver SUM starts, with period-16 and recursive-tolerance-triggered explicit checkpoints.

## Ready evidence and its limits

- **Exact source/build preservation:** one new read-only integrity check in `integrity-capture-v1` passed in 1.995 s. It matched both candidate and returned 1,004-file source inventories and the whole 1,018-file build against the pinned static proof; it verified all static-proof companions, portable files, fixtures and saved ACK-result/receipt identity. It did not rerun the static parser or any solver.
- **Actual linked matrix/storage proof:** all 1,000 owners and 4,000 initialized CSR/owner-tag objects, 7,982,000 initialized bytes, were already checked. Maximum low section/load endpoint is 46,000 B, leaving 2,128 B below the unchanged 48,128-byte gate. Dynamic stack and loaded execution remain unproven.
- **Source/abstract lifecycle regressions:** preserved `tests-v2` passed. They cover inherited controller functions, unchanged natural-Neumaier operator, buffer reuse, cold start, single setup/unblock, all 400 abstract epochs and invalid epoch/mode cases. They do not prove native callbacks cannot stall.
- **Host mathematical auditor:** `resident_integration_v1/endpoint_audit.py`, SHA `4c4f9973723de37364b630cfbc4f2277c0ee2ee5d549ecae75bdc93d702c9e13`, has 12 preserved passing tests in `endpoint-tests-v2`. It joins the original H32/chi/B and geometric permutation with an existing independently checked FP64 KKT reference. It does not compute a new reference or read a CPU trajectory.
- **One-entry portable/raw pipeline:** `raw_audit.py`, SHA `254f3eb2bb497b8d3ef2c907241f32e8e7af6471ee575e2f55d2b762d6234e76`, and the driver have 19 preserved passing tests in `runtime-tests-v1` (including inherited endpoint tests). They cover one chi/B upload, one start, ordered reads, stop, complete raw joins and launch/readback/stop failures. These are deliberately synthetic mock sessions, not native solves.
- **Progress is already compiled:** QFP records exist for ABI start, H entry/completion, updates, checkpoint outcome/residual bits and terminal reason. A future supervisor can observe existing logs; no new source or diagnostic compile is needed. Log observations may help scheduling but cannot replace terminal readback.

The frozen dense driver reads 28 transfers: seven initial reads, one prepared-input echo and twenty final reads. It verifies the entire input, complete exported dynamic state, owner tags/row pointers and the first 16 CSR value/column entries per owner, initially and finally. It does **not** read every CSR tail. Preserve this explicit scope unless a separately reviewed portable version intentionally expands it; do not claim complete runtime matrix persistence from prefixes.

Endpoint acceptance requires native clean reason 1, online projected residual <=5e-7, independent original-order residual <=1e-6, maximum charge error <=1e-6 and scaled neutrality <=2^-24. The final operator input must equal actual terminal q. First Hp is replayed exactly from captured first p; final Hq from actual terminal q. The inherited final-gradient replay conditions on captured division words and does not qualify division/sqrt or every intermediate recurrence. A successful run can establish a complete independently accepted endpoint with those stated limits; it is not full machine-arithmetic certification or a publishable comparative result by itself.

## Missing before a future launch

1. **Fresh ABI27 admission assembled from existing evidence.** Join the pinned source manifest, exact complete build, all-owner static proof, cold fixture and actual preserved compile receipt/ACK. Authenticate the producing code and evidence rather than accepting `all_initializers_verified` or `compile_ack_verified` as unauthenticated booleans. Close RPC/export/source joins for the 20 arrays plus `start`; keep all actual compute and I/O images. No fresh compile is necessary.
2. **A source-specific outer runtime package/supervisor.** Reuse the proven lifecycle/custody design but bind this ABI27 driver, geometry, input-only upload, complete compiled tree and fresh namespace. Do not use the old two-H adapter unchanged or copy a historical deadline. Exclude the KKT reference, oracle code, mock sessions and supplied q states from the remote payload. Keep root as the sole remote owner.
3. **A long-operation contract that actually fits the new authorization.** Pin current boot/process identities, helper/container/runtime versions, sole scientific process ownership, RAM/disk/log limits, shutdown state, hard runtime deadline and publication/retrieval reserve. Use one launch and no blind retry of an uncertain launch. Choose and disclose an external timeout as a resource bound, not a promise that the native 200/400 cap will finish.
4. **Outer post-run release audit.** Bind exact source/build/admission/driver bytes to raw session files, process custody, fatal/timeout/descendant status, terminal receipt and actual retrieval ACK, then run the existing ABI27 raw/endpoint audit. Its current result deliberately says native custody is pending. All joins must pass before reporting a native accepted solve.
5. **Targeted non-scientific tests for the new glue.** Reject wrong ABI/source/input/build/receipt/ACK/RPC, boolean-for-integer admission fields, extra payload/solution files, cross-namespace paths, stale boot, duplicate launch, incomplete readback/stop, fatal simulator output and mismatched raw capture. Exercise error/cap preservation. There is no reason to repeatedly rerun unchanged derivation or synthetic numerical tests merely to appear prepared.

These are local preparation tasks worth doing before allocating a long VM slot. An exact future calendar deadline and the external runtime/resource policy are still required before freezing launch controls. This checklist neither creates that admission nor authorizes a new window.

## Wall-time planning and honest stop rules

The closest actual dense-natural two-H run is `continuation_research_20260926/dense_natural_runtime_v1/retrieval-v1/retrieved`. Its clean runtime process took **2,200.028 s (36.67 min)**. The first post-start `final_input_bits` read waited **1,817.221 s**; that interval includes asynchronous two-H work, cold setup and transfer, not pure H latency. The remaining approximately 383 s covers other operations and is not a guaranteed future overhead constant.

Retained audited device intervals were 877,803 cycles for common cold setup plus two H, 89,050 from local root setup to H1 entry, and 394,442 between H1/H2 entries. Applying that throughput to `(89050 + H*394442)` gives the following **illustrative operator-only scenarios**:

| Scenario, not a convergence prediction | Updates K | Checks C | H=K+C | Solver SUMs | Cycle-scaled hours |
|---|---:|---:|---:|---:|---:|
| Illustrative cold trajectory | 52 | 5 | 57 | 622 | 12.98 |
| Reach update cap, periodic checks only | 200 | 13 | 213 | 2,322 | 48.36 |
| Reach maximum H cap | 200 | 200 | 400 | 4,005 | 90.78 |

The 57-H tuple also appears in synthetic audit fixtures; it must never be cited as an observed native trajectory for this binary. These estimates omit resident scalar work, readbacks and evidence retrieval; simulator event throughput can also change. None is a rigorous lower/upper bound. Native iteration count and full-solver throughput have not been measured. In particular, a 24-hour authorization would permit a bounded attempt, not establish that the unchanged cap can finish.

Defensible future stopping rules:

- Launch only when all admission checks pass and the **entire external bound plus publication/retrieval reserve** fits the explicit window. A 13-hour authorization is not justified solely by the 12.98-hour scenario.
- Observe existing QFP timestamps and epoch/update progression without changing inputs, tolerances, caps or source. Use measured completed-H rates to update scheduling estimates while preserving the full run's identity; do not label an estimated rate a proof of convergence or completion.
- Stop on a fatal runtime/protocol/resource failure or the predeclared external deadline, retain partial logs/custody and report an incomplete attempt. Do not change the 200/400 cap, supply a warm endpoint or silently restart to manufacture a terminal result.
- Lack of a new QFP line alone does not prove a hang: an H can be long and stdout may be buffered. A no-progress stop rule needs a reviewed relationship to process health and expected logging, not an arbitrary short polling timeout.
- Reason 2 is an audited iteration-cap nonacceptance; reason 3 is reported error; reason 4 is zero-RHS failure. Only a full clean reason-1 endpoint passing independent gates is accepted. A progress probe or partial trajectory is engineering evidence, not the requested full-size result.

No new source, compiler, simulator, scientific solver or network action was used in this review. The single new bounded check only read existing files and recomputed hashes/counts/planning arithmetic.
