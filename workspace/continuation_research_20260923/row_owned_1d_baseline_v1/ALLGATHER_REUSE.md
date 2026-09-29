# Exact allgather reuse: source-only feasibility review

The preserved CHO row/column `mov32` exchange is a practical ancestor for a
stronger row-owned baseline. It is an existing implementation idea, not new
methodological novelty. No prototype, compile, simulation or performance estimate
was produced in this review.

## Minimum bounded change

The current operator has one contiguous three-word owner block per PE and one
3000-word final `global_q` buffer. Its READY callback seeds the owned block, then
calls `allreduce(3000, &global_q, ADD)`; its GATHER callback validates the vector
and runs the complete-row dots. See `source_tools/kernel.csl:160`, `:171`, `:174`.
The native library supports ADD/MAX, not a drop-in COPY/allgather operation
(`source_tools/candidate-v1/source/third_party/cerebras_allreduce/pe.csl:187`,
`:265`). Changing an operation enum does not remove zero-filled traffic.

A minimal separate candidate would replace only that gather:

1. Each PE seeds `global_q[3*owner : 3*owner+3]`, preserving the existing
   finite-normal/zero and signed-zero normalization policy.
2. Reuse the exact bidirectional row-stage state machine for39 stages. Each
   transfer moves one owner's three contiguous words directly into their final
   positions. Afterward every PE owns its physical row's120 words.
3. Reuse the batched column-stage state machine for24 stages. Each north/south
   transfer moves one120-word physical-row block into its final location.
4. After both send and receive streams finish the last stage, enter the existing
   GATHER-completion validation/row-dot body. Keep PRECHECK, READY, DONE, solver
   scalar reductions, CSR values/indices, Neumaier row arithmetic and acceptance
   gates unchanged. Do not unblock the host at gather completion.

This is63 dependent exchange stages, not63 cycles. The first comparison should
keep the existing zero-fill loop and validation costs; removing initialization
is a separate optimization that needs complete overwrite/repeated-call proof.
The current interleaved-by-owner layout permits ordinary contiguous `mem1d`
DSDs for both3-word and120-word messages. The old planar two-RHS `mem4d` packing
and its XDSR/scalar-register resources are unnecessary here. The existing12KB
global buffer can remain; another full-size dummy/scratch buffer should not be
introduced casually or assumed optimized away.

## Exact reusable sources

Paths below are relative to the workspace; CHO files are under
`wafer-qeq/experiments/006_cho105_sparse_wse/`.

- `pe_m3_allgather.csl:125`–`:206`: concrete send/receive `mov32` DSD helpers.
  `:209`–`:222` wait for both streams before activating the next stage;
  `:245`–`:369` implement row/column progression. Its `finish_exchange():224`
  unblocks the host, so that terminal behavior must not be copied into a resident
  operator. It is fixed at15x7, two words per owner.
- `pe_m3_dual_rhs_batching.csl:542`–`:580`: repeated in-solver completion rejoins
  arithmetic through `finish_p_gather`, rather than returning to the host.
  Its batched column branches at`:605` and`:686` move one combined row block per
  direction; the shared progression starts at`:748`. This is the better
  integration ancestor. Its planar address maps at`:138`–`:162` must be replaced
  with our contiguous3/120-word maps, not copied literally.
- `layout_m3_geometry_batching.csl:10`–`:70`: alternating directional colors,
  three exchange tasks and geometry-specific neighbor routing. This keeps the
  old two-word CHO source and N105 constraints; it is not a general N3000 module.
- `profiling_20260905/multirow_v1/device_v1/SOURCE_PORT_LEDGER.md:36` explicitly
  records removal of all exact-gather tasks/routes from the prior multirow port.
  That three-row-per-PE port does not supply an already-qualified exact gather.

Reviewed source SHAs:

- `pe_m3_allgather.csl`: `f4b3249160f4cee085984d2e686241336e57e21936d1f073ebbb2bc5753e3c89`
- `pe_m3_dual_rhs_batching.csl`: `9b4340bcfec1b0a8721bdc814ca5153dc9528533d914c2e54e4579eef205a8d8`
- `layout_m3_geometry_batching.csl`: `fe80227221b48834de01b39826a441c0ed5c00ae506f5d03f070d006e0a8af8c`

## Resource and correctness constraints

Old exact routing uses8 directional colors,4 input/output queues,3 local tasks,
DSR2 for asynchronous sends andDSR3 for concurrent receives. Current1D scalar
collectives use color7, input queue3/output queue6, DSR1 and task IDs8/9/22/23.
The old numeric assignments conflict; route/queue/task resources need an explicit
new allocation, not a pasted layout. The DSR2 row-dot arithmetic runs only after
gather completion, so phase-exclusive reuse is plausible, but both asynchronous
streams must be retired before arithmetic or the next scalar collective starts.

All owner offsets are below3000, stage counts below40 and message extents at
most120; these fit the old signed16-bit address/stage arithmetic. This does not
prove compiler fit, task-table fit, safe repeated entry or runtime correctness.
New reset logic must cover stage/send/receive/completion state on every call.
Full gather correctness requires bitwise complete-replica validation on suitable
multi-call tests; sparse readback plus correct Hq proves a narrower output result.

## Traffic model, explicitly not timing

For40x25 PEs and3000 owner words, row-then-column replication routes each word
over39 horizontal links plus40*24 vertical links:999 links in total. This is
2,997,000 payload word-hops, the full-replication tree count3000*(1000-1).

The preserved library reduces each full vector to the right edge in every row,
then performs a column reduction in all40 columns, then broadcasts from the
bottom-right root. The column state has no `last_px` condition: see the exact
vendored `pe.csl:468`–`:476`, using each PE's uniform height from `layout.csl`.
Its source-level payload count is
3000*[25*(40*39/2)+40*(25*24/2)+(1000-1)] =97,497,000 word-hops. This comparison
omits headers, control wavelets, packetization, queue effects, scheduling and
callback costs. It is not a latency, bandwidth, energy or simulator-speed ratio.

Review correction: the first draft incorrectly counted column reduction only
on the rightmost column and reported62,397,000. Source reinspection confirmed
all-column execution;97,497,000 is the corrected source-only count. No run or
measurement changed.

The relevant caution already exists in our CHO evidence:
`M3_EXCHANGE_COMPARISON.md:13` records exact2D6888 cycles versus SUM5894 for the
small15x7 exchange. `M3_GEOMETRY_BATCHING_RESULT.md:39`–`:58` records batched exact
improving over split exact across six geometries while still slower than the SUM
control. Those measurements do not predict this3000-row case in either direction.

Decision: exact allgather is a justified stronger-baseline candidate after a
native accepted solve is established, or as an isolated gather/operator test if
the current gather is demonstrably limiting. It is not yet a demonstrated win.
