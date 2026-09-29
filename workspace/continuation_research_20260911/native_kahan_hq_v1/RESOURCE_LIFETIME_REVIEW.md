# Independent resource-lifetime review

Status: PASS_SOURCE_CONDITIONED_LIFETIME_REVIEW. No remaining blocking issue found
in the reviewed active path. This is a read-only source review, not compiler,
simulator, numerical, memory-fit, liveness, or performance qualification.

## Reviewed ownership transitions

- The wrapper admits one host entry while inactive. Its consecutive epoch check,
  preparation count, two transpose phases, native start count, and native callback
  count are checked before accepting DONE. The only reachable preparation call
  is the completed READY collective callback; reset therefore precedes new native
  traffic and follows the previous call's accepted completion.
- Transpose has one armed local send or receive per off-diagonal PE per phase.
  The completed-allreduce state-entry hook consumes that MP callback and returns,
  preventing it from falling through into a second stale collective callback.
  A local phase barrier is entered only after local MP completion (or by an idle
  diagonal). Native gather starts only after the final common transpose result.
- Each north/south receive buffer is marked unavailable before receive and is
  released only after its completed payload is synchronously copied into the
  gathered column. Local and received chunks cover eight disjoint three-word
  slots. The Q_READY handoff requires both physical reset-send completion flags,
  both trains stopped, local copying complete, and the receive completion flags.
  Reset requests alone are not treated as physical completion.
- `reduction_started` is set before the sole `f_q_ready()` invocation. The wrapper
  changes BODY to Q_READY before invoking its collective. Its completed callback
  returns to BODY and calls `begin_carry()` once; native phase/count checks reject
  repeated entry. No horizontal packet receive or arithmetic is armed until this
  local collective completion.
- The east carry receives exactly 49 words into one packet. The receive callback
  clears the receive lifetime and snapshots the raw packet before arithmetic.
  Explicit arithmetic DSR operations are synchronous; prefix observation is
  copied to a separate buffer before the packet is sent east.
- Only the east-send completion callback clears the send lifetime and calls
  `begin_west_receive()`. That function may then poison/reuse the first 25 words
  for the west result. Neither packet storage nor its DSRs are reused while the
  east transfer is active. The last column commits directly after computation.
- West receive completion snapshots the raw 25-word packet before committing
  three owned outputs. A nonfirst column then sends that fixed packet west and
  completes only from its send-completion callback; the first column completes
  locally. The final guard requires no armed transfer and no prior completion.
- Native completion changes BODY to DONE before starting its collective. Local
  carry/return transfers are finished before shared DSRs are reassigned. The
  imported collective reaches STATE_DONE only through its completion/unblock and
  teardown lock, so its local callback releases those DSRs before the next phase.
  Different PEs may enter phases at different times; native route colors 1..6
  and collective color 7 are separate, and DSR ownership is local to each PE.

## Error handling and scope

The initially observed log-and-continue lifetime guards were corrected before
this result: `start_gather`, `begin_carry`, `compute_block`,
`begin_west_receive`, `commit_and_return`, the armed/reentrant part of
`complete_hq`, and all four horizontal callbacks now log and return before
unsafe packet/DSR access. Such an impossible internal-state violation may stall
and must fail under the bounded runtime watchdog; it is not a recovery path.
Completed-packet tag/data/arithmetic errors can retain the fixed drain schedule
and are rejected by receipts. The review assumes the documented hardware
completion semantics of the retained SDK-derived primitives; it does not prove
those semantics or compiler allocation by source inspection.

Some unreachable legacy declarations/functions remain. Their allocation is not
assumed away: the actual generated auxiliary inventory and per-PE ELF gate must
still establish resource fit. The independent saved-data arithmetic audit must
still establish the numerical result after any authorized native operation.

## Reviewed source hashes (SHA-256)

Paths below are relative to `source/benchmarks/spmv-hypersparse/src/`.

| File | SHA-256 |
| --- | --- |
| kernel.csl | eab5ce3a357e4863aadd37f09f1066933039e6cf64071459d7bb789b68fd9b74 |
| layout.csl | 14c99833def0b4c2b6fd95f9695ef11ff0e3afbb8f3e5f88274f0f3b21561eae |
| hypersparse_spmv/pe.csl | f76c2e93bc265aed4e2050bbd12376e0e12035fe557e742515ee0cf21060b165 |
| hypersparse_spmv/layout.csl | b3f53a98479e28ef8a256e9fc6e6b793b174aa7e3905501726ca5353a06599df |
| third_party/cerebras_allreduce/pe.csl | 9d1d28edb72e757ecfe07d5bd18514bf729186bf5faac994b391d6c5346b8fa3 |
| third_party/cerebras_allreduce/layout.csl | c8cfc8e1ac6dbdffd35fb59d8b615f007ba7988a8e8958bb9dbe44957a0af6d3 |

No source was edited during this review. No network, compiler, simulator, solver,
or new scientific arithmetic was executed by this reviewer.
