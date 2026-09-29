# E3a transport design: 21 endpoint-disjoint phases per product

## Decision and supported progress

Advance the **endpoint-disjoint schedule to a bounded implementation/compile
proposal**, not to a QEq experiment. The saved CHO105 factor graph has exactly
220 directed G owner-pairs on a 5x7 grid (three original-order rows per owner).
A deterministic first-fit matching schedule packs them into **21 phases**.
GT reverses those pairs in the same phases: **42 phases per G/GT pair**, instead
of the E2 serial proposal's 440. The phase count is a schedule property, **not
a measured speedup, simulator runtime prediction, or fabric safety proof**.

| Fixed schedule construction | G phases | G+GT phases | Largest batch | Corrected packed-data maximum/PE |
|---|---:|---:|---:|---:|
| One pair per phase | 220 | 440 | 1 | 7,486 B |
| Lexicographic first-fit, endpoint-disjoint | 21 | 42 | 17 | 1,914 B |
| Lexicographic first-fit, inclusive rectangle-disjoint | 95 | 190 | 15 | 3,986 B |

All three preserve the same 220 messages per product. No factor values were
opened, changed, thresholded or rebuilt. No runtime was measured or optimized.
Maximum endpoint degree is 19, a lower bound on single-role endpoint phases;
21 is not claimed optimal. Rectangle exclusion is only a conservative routing
idea if a separately qualified route stays inside each box. Actual SDK routing
was not established, so that variant is not an automatic safe fallback.

## What was implemented and checked

`schedule.py` consumes only the exact E2 topology SHA
`3b6f7041ecda81091ed229b0f3f5db69c44211cad178c06202772237be68d81f`.
It emits all G/GT edge lists, per-owner u16 role/peer tables and pair censuses
in `SCHEDULES.json`, plus a summary. The v1 summary's memory totals are superseded
by `MEMORY_LEDGER_V2.json`; all original outputs remain intact.

`protocol_model.py` implements an application-level gather/cache state machine.
`test_design.py` separately checks exact edges, reciprocal tables, demand
coverage, two completion orders, reverse symmetry, wrong tags, nonfinite payloads,
duplicate completion, premature join/reuse, epoch limits, and drain-then-reject
after bad application content. **10 tests passed**, in two bounded local child
invocations (generator then tests), both exit 0 with no timeout. Tests and
generator have the same author; this is not independent native qualification.
Opaque finite payload bits are used, not factor arithmetic or a QEq solve.

## PE-local representation

- `owner = 5*y + x`, with x in [0,4], y in [0,6], and original rows
  `[3*owner, 3*owner+1, 3*owner+2]`. No geometric reorder is introduced.
- Each PE receives exactly its own K-entry schedule row at layout time. Bits
  [5:0] identify peer (63 for idle), bits [7:6] encode idle/G-send/G-receive
  as 0/1/2, and higher bits are zero. GT swaps send/receive without changing peer.
- A K-entry u16 count table is common to all PEs. For endpoint scheduling K=21,
  these two arrays occupy 84 packed bytes/PE, not 35 copies per PE.
- A private 105-u32 cache allows direct CSR global-column indexing. Each source
  sends its complete three-word block once per demanded destination owner.
  This deliberately trades a 420 B cache and some surplus words for simple,
  auditable addressing. It is not a minimum-byte schedule.
- Demand masks include the local owner and all remote source owners. Missing,
  extra or duplicate blocks prohibit acceptance. CSR evaluation must never
  read unpopulated entries. See the lifetime/buffer accounting in
  [MEMORY_CORRECTION_V2.md](MEMORY_CORRECTION_V2.md).

## Proposed wire application contract

Each fixed-length SDK message carries **five u32 application words**:

1. `(product_epoch << 16) | (kind << 10) | source_owner`.
2. `(phase << 16) | (purpose << 8) | destination_owner`.
3. Three payload words, preserving their f32 bit patterns.

Kind 4 is G, 5 is GT; old transport kinds 1/2/3 remain distinct. Purpose 0 is
setup and 1 is preconditioner application. Epochs are 1..402, phases 0..K-1,
and owners 0..34. Reserved bits must match the exact expected header words.
Each receive validates both tag words, finite payload bits and write-once
coverage before updating the cache. Native local inputs need their own finite
check, not merely the remote packet check.

The proposed maximum of 402 products is 2 setup products plus at most
2*200 application products under the preserved 200-update controller cap.
It requires the integration to prove the cap is checked before another
application and that every restart has exactly one charged application.
Counter exhaustion is terminal failure, never wraparound or reset within a
solve. H epochs remain separate. This controller integration has not been made.

220 messages yield 4,400 application bytes/product. Counting the inspected
SDK's one-word message header yields 5,280 bytes/product. Neither quantity
includes hop replication, routing overhead, reductions, or total fabric traffic.
The second application tag is intentional overhead relative to an earlier
one-tag/four-word sketch; fewer phases do not mean fewer messages or bytes.

## Native phase state machine to implement, not yet implemented

1. Enter only with H idle and its asynchronous flag clear; old pilot and
   transpose arms must be clear. Initialize MP on **all** PEs, including transit
   PEs, then cross a common ready boundary before first factor traffic.
2. Freeze the local three-word operand, reset/poison cache, set only the local
   owner bit and local values, and select the phase's role/peer.
3. Arm one expected event before issuing send or receive. An idle PE goes to
   the common join without a transfer. Never issue send and receive on the
   same PE in the same phase; `recv_message` begins with a synchronous receive.
4. The expected completion validates RX or accounts for TX and clears the arm.
   Bad application data set sticky error but do not abort a peer's prescribed
   traffic. Neither TX nor RX storage may be reused before completion.
5. Every PE enters one SUM join using a separate four-f32 payload. Require
   global send/receive counts equal the prescribed pair count, and zero error
   and invalid-state sums before accepting the phase. On an application error,
   drain remaining predetermined phases, retain failure and skip factor math.
   A missing native callback needs external bounded termination, not a join.
6. After the final join, check exact demand masks, evaluate the three CSR rows
   in the frozen order/precision, and preserve middle or output witnesses.
   A second product consumes the complete middle only after the first joins.
7. Return setup w or apply y through an explicit factor-finished continuation.
   Clear ownership only after the final common join and state checks. Do not
   use an old pilot reduction callback as if it were a factor callback.

In a global error case the implementation must choose a single consensus drain
state; this model only exercises malformed application content with all expected
callbacks still arriving. It is not a recovery model for missing fabric messages.

## Exact SDK/controller constraints found in preserved sources

`SOURCE_BINDINGS.json` binds the retained rel-sdk-2.10.0 build
`202604012315-1813-1394a6ea` sources, ABI30 selective parent and all-reduce module.
This turn did not observe the VM or assert that its installed SDK still matches.

- The preserved message-passing implementation accepts fixed lengths 1..31,
  sends an SDK header synchronously and payload asynchronously. Zero length
  means a control-terminated stream, not an empty packet. This design uses 5.
- `recv_message` reads a synchronous SDK header and uses its decoded payload
  length for the asynchronous receive. There is **no receive-capacity argument**.
  A five-word RX array is safe only under the closed, source-authenticated
  fixed-length sender contract. Our Python wrong-length rejection cannot make
  an oversized native receive safe. Corrupt/zero/oversized SDK headers are
  excluded; no memory-safety claim is made for them.
- MP bank14 uses colors14..18, input queue2 and output queue7 in the preserved
  parent. H uses colors1..6; reduction uses color7. No new router is designed.
  Distinct colors and endpoint matching do **not** prove absence of contention,
  resource deadlock, or arbitrary-pair progress.
- Completion task22 is shared with the all-reduce state entry. The old external
  completion hook is selected when the reduction state is DONE and currently
  serves the transpose transport. A new discriminated factor arm/continuation
  must be integrated there, with duplicate/early/late event checks. Task22 itself
  carries no epoch token: this model's abstract event identity cannot prove
  safety against arbitrary delayed/spurious task activation.
- `before_root_broadcast` has old transpose/setup cases. Factor joins must not
  overwrite the common-root timing stamps or be misclassified as pilot solves.
- Existing transpose concurrency is limited precedent, not qualification of
  these arbitrary 220 owner-pairs. Simultaneous transit and early reduction
  traffic must be qualified on the actual SDK simulator.

Historical public API context agrees on reserved colors, initialization and
caller-sized receive buffers, but is **SDK 1.4**, not authority for build2.10:
[Cerebras message-passing library documentation](https://cerebras-sdk-docs-140.netlify.app/csl/language/libraries_wse3).
The exact retained implementation is the source authority used here.

## Scientific and publication boundaries

The opportunity is narrower than a speedup claim: E2 showed fewer H products
with a fixed factor, but serial factor communication could erase that advantage.
This design removes a specific serialization assumption in the proposal. Whether
it fits, runs correctly and wins cycles remains unknown. It does not reverse
E2's failed robust host-benefit gate or provide new generalization evidence.

No new factor arithmetic, host solve, CSL compilation, simulator run, SSH/VM
operation or physical-WSE execution occurred. No complete FSAI-versus-strongest
accurate native comparison exists. Previously exposed CHO frames are not a
holdout. Full recurrence/H replay, complete factor-construction replay, and
broader-system evidence remain separate gaps. The accepted water3000 run and
CHO105 5.8279% case-specific result keep their original limitations unchanged.
