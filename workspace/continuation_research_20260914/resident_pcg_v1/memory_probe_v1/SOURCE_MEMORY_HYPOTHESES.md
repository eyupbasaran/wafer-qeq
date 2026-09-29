# Source-memory hypotheses after the first resident-pilot link failure

Source-only review, 2026-09-14. No candidate edits, compiler invocation, runtime,
threshold change or cleanup was performed for this note. Proposed interventions
below require measurement; none is a measured saving for the failed pilot.

## 1. What is known

The failed full-grid compile returned no compute ELF or retained object. It
reported memory placement failures, but provides no excess-byte figure and no
identified limiting owner. It is therefore premature to attribute the failure
to either arrays or code alone.

The preserved seed0 operator has measured linked storage. Extracting its existing
`baseline-linked-selfcheck-v2/result.json` by authenticated **owner**, rather than
array index or filename ordering, gives:

| Owner | `.data.lo` | `.text` | `.data` | `.bss` | Task table | Static end |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 0, corner | 400 | 25,388 | 9,084 | 5,748 | 1,024 | 41,648 |
| 519, prior limiting owner | 432 | 27,256 | 9,088 | 5,804 | 1,024 | 43,616 |
| 999, bottom-right root | 392 | 25,980 | 9,080 | 5,780 | 1,024 | 42,256 |

All quantities are bytes; alignment gaps explain differences between section
sums and endpoints. Root999 was not the old worst image. Added root-specific
math/timing code can change that ranking.

The old worst endpoint leaves5,536B below49,152B. Adding the pilot's1,740B named
backing leaves3,796B arithmetically, or **2,772B after the unchanged1,024B reserve**.
Neither figure accounts for new instructions, DSD initializers, pointers,
compiler temporaries, changed alignment, or stack. This is a budget, not a fit
bound. The failed compile never reached the stricter48,128B audit gate.

## 2. Highest-value specialization hypothesis: exclude dormant Kahan machinery

The ordinary pilot calls mode0 only. Nevertheless, `h_mode` remains a runtime
variable in the shared native module; the wrapper still calls `reset_hq()` on
every ordinary H, and `reset_hq()` writes the complete Kahan packet. The wrapper
also retains its Q_READY branch/callback. Passing mode0 at runtime alone does
not establish compiler removal of mode1 code or its backing.

The following source allocations are also present as actual `.bss` symbols in
the preserved baseline on owners0,519,999:

| Named backing | Declared and baseline symbol bytes | Ordinary-only relevance |
| --- | ---: | --- |
| `spmv_mod.hq_packet[241]u32` | 964 | Kahan sum/correction carry; currently still poisoned by shared reset |
| `q_column_bits[75]u32` | 300 | Kahan gathered input; ordinary path retains and checks its poison |
| `spmv_mod.arith_left/right/result[1]f32` | 12 total | Explicit Kahan arithmetic helper backing |
| **Subtotal** | **1,276** | Existing storage, not demonstrated removable bytes |

Q_READY result/time/status arrays plus `tq[3]u16` declare another34B. They currently
carry ordinary-zero protocol evidence. Mode/epoch/phase/armed scalars and DSD
initializers add smaller objects, but some also enforce ordinary epoch and drain
invariants. Do not count their wholesale removal as safe savings.

A prospective ordinary-only module could omit `compute_block`, carry RX/TX and
commit/return code, Kahan arithmetic helpers, gather dispatches, the packet and
gather backing. This can affect `.text` as well as BSS. Its instruction reduction
cannot be estimated from source line counts. Required proof before use:

1. Mode1 is structurally unavailable, including callback/task-entry branches;
   merely changing a host argument is insufficient.
2. A revised ordinary reset preserves epoch, output-poison, completion and drain
   checks without touching removed storage.
3. Ordinary north/south compute association, merge order, redistribution and
   allreduce ordering remain unchanged; every repaired row-TX lifetime remains.
4. A prospectively revised ABI removes impossible Q_READY/poison observations
   explicitly. Do not fabricate zero-valued evidence for deleted arrays.
5. Matched representative objects show actual section/symbol changes, followed
   by all-PE memory and numerical requalification before any runtime claim.

This specialization is appropriate to a **checkpoint-deferred two-update pilot**.
The maintained full-solver policy still needs an initial paid checkpoint,
periodic/candidate/cap checkpoints and fresh-residual handling. Permanently
discarding accurate checkpoint support would change that algorithm. An ordinary
pilot fitting after specialization does not prove an integrated full solver fits.

## 3. Ordinary scratch is not dormant Kahan storage

With R=120 and local vector length3, the native ordinary operator declares:

- Four directional value buffers:4*120*4 =1,920B.
- Four directional row buffers:4*120*2 =960B.
- Two repaired row-TX scratch buffers:2*120*2 =480B.
- Four north/south input train buffers:4*3*4 =48B.

The3,360B output/row/scratch subtotal is live in ordinary SpMV. East and west
transmissions can overlap, and their row scratch is released only after each
direction's completion callback. Removing or aliasing those480B would undo a
qualified asynchronous-lifetime repair.

For a future combined operator, there is a separate **overlay hypothesis**:
ordinary north/south value storage totals960B, equal to the240 Kahan numerical
payload words, with the4B tag separate. Mode1's gather branches do not use the
ordinary y-value buffers. This is an attractive source-level relationship, not
a proof that the current separate arrays are contiguous or safely aliasable.
An overlay needs one intentional backing/layout, valid typed views/DSDs, proof
that all previous ordinary transfers are drained, and proof that no checkpoint
carry remains live when ordinary initialization resumes. Do not introduce this
additional lifetime change merely to get the next diagnostic compile to fit.

## 4. Pilot state and code-growth hypotheses

`pilot_live[16]f32` declares64B. Indices0,1,2 hold den,d,rho and are read. Index3
receives alpha but is never read;4..15 are only initialized. Shrinking to four
slots offers48B of declared backing reduction; removing the write-only alpha
slot as well offers52B. Update initialization bounds separately from the16-word
status loop. No address escapes from pilot_live were found in this fragment.
The compiler may already eliminate some capacity, so measure the emitted result.

The larger uncertainty is code. The baseline already spends25–27KB on `.text`.
The new callback dispatch contains many phases, bounds/status guards, division
and square-root calls, and explicit arithmetic helper sequences. `pilot_add`,
`pilot_mul`, projections and dot helpers reload explicit DSRs. Fixed-extent
initialization/capture loops may be expanded, and repeated helper sites may be
inlined or specialized. Neither inlining nor a specific duplication cost is
proven without object/disassembly evidence.

Measure the unchanged failed fragment first. Inspect `.text`, function/symbol
sizes when emitted, repeated native division/sqrt sequences, DSD low-memory
initializers and spill/temporary objects. A code-only restructuring must keep
the separate FP32 rounding order, all24 SUM phases,19 divisions,3 square roots,
early checkpoint/error branches and callback release semantics. Do not exchange
division for reciprocal multiplication or fuse updates to obtain smaller code.

## 5. Observation storage: substantial, but not free scratch

These arrays are written during the run and retained until terminal readback.
They are **not ELF read-only data**. Exact exported backing is:

| Export | Bytes/PE |
| --- | ---: |
| Immutable-input echo chi/B | 24 |
| Pilot status | 64 |
| Two q/r pairs | 48 |
| Twenty-four local SUM contributions | 96 |
| Forty-six actual global/div/sqrt scalars | 184 |
| Two105-word H records | 840 |
| Root-used timestamps, allocated on every PE | 342 |
| **Exported subtotal** | **1,598** |

The remaining142B of the1,740B named budget is five3-word working vectors60B,
pilot_live64B, arithmetic backing12B and timestamp scratch6B. Pointers and scalar
control objects are outside that named-array total.

The H records contain48B of actual p1/Hp1/p2/Hp2, leaving792B of protocol fields,
duplicate outputs and other observations. That792B is a potential evidence-ABI
compression target, not gratuitous storage: it verifies both epochs, source
redistribution, queue drain, output alias and lack of Kahan execution. Replacing
it requires a new validator and a precise statement of lost observability.
Retain actual p/Hp and q/r, actual local SUM contributions, and all necessary
scalar values/operands for independent numerical replay.

Root-only clock allocation could avoid most of342B on nonroot PEs, but a runtime
`if(IS_ROOT)` around writes does not eliminate an exported342B declaration.
It requires compile-time allocation/ABI specialization and changed readback.
It cannot shrink the root's own clock footprint. Similarly, saving global
scalars only at root changes today's direct all-PE agreement evidence; it is not
a drop-in deletion of184B from every image.

## 6. Recommended measurement order

1. Compile unchanged baseline and failed candidate for identical representative
   owner parameters, retaining real40x25 geometry and exact matrix data. Separate
   instruction growth from data/BSS and DSD/alignment growth.
2. If dormant checkpoint code/storage is a material contributor, test an
   explicit ordinary-only specialization as one isolated diagnostic change.
3. Trim unused pilot_live capacity as a low-risk, small independent change.
4. Consider observation compression or helper restructuring only against the
   measured dominant section, with revised source/ABI/numerical review.
5. Preserve the49,152B architectural limit,48,128B prospective static gate and
   all old evidence. Representative fit is diagnostic; require the all-image
   gate and actual runtime audits before claiming resident PCG success.

Source pins: candidate kernel
`dcdb969c41d1a81ca30e58a798399feede682db2f41b35f3f9df9ca2d876b278`;
native hypersparse PE
`cbf2b533632adb12297bc4a4d8605739a7d58a0d01ab3df458971df4d93e717b`;
pilot fragment
`9c9730ae64f6921f2135f24d664327bf3d0d5ca661e5eb7537c6659382ed508c`.
Baseline section/object evidence is the preserved
`memory_review/baseline-linked-selfcheck-v2/result.json`; failure evidence and
limits are recorded in `memory_review/COMPILE_FAILURE_REVIEW.md`.
