# Status

M1 frame-zero solve: **implemented, independently host-validated,
CSL-compiled, and deterministically replicated twice**.

M2 full 16-frame linear trajectory replay: **implemented, independently host-
validated, and deterministically replicated twice**.

M3 exchange-only 2-D exact allgather, equal-payload Hamiltonian snake, and
matched frozen-M1 allreduce control: **implemented, bitwise host-validated,
CSL-compiled, and each replicated twice**.

M3 one-update PCG integration: **implemented as matched control/exact paths,
bitwise host-validated, CSL-compiled, and replicated in two pairs/four fresh
simulator invocations**.

M3 full-solve PCG integration: **implemented as matched control/exact paths,
independently chemistry-validated, CSL-compiled, and replicated in two
pairs/four fresh simulator invocations**.

M3 dual-RHS transfer batching: **implemented as matched control/split/batched
paths, bitwise and independently chemistry-validated, CSL-compiled, and
replicated in three deterministic Latin blocks/nine fresh simulator
invocations**.

M3 Gate E-A reciprocal-geometry batching: **passed and sealed across all six
rectangles after compile/resource audit, 18 timer-free C/S/B qualification
invocations, and the complete 54-invocation retained cohort.**

Implemented:

- checksum-verifying chemistry and source-evidence loaders for the exact
  16-frame converted CHO105 payload;
- 15 x 7 one-atom-per-PE fixed-union ELL preprocessing;
- explicit `H t = -1` to `H t = +1` normalization;
- ordered float32 host SpMV oracle;
- SDK 2.10.0 official allreduce baseline for dual-vector replication and
  checksum reduction;
- host runner, timing capture, status checks, and focused tests;
- pinned third-party hashes and Apache-2.0 provenance;
- ordered-f32 one-update oracle and exported device intermediates;
- distributed Jacobi-PCG with independent RHS masks, shared sparse traversals,
  reliable residual refresh, fail-closed statuses, and constrained-charge
  reconstruction;
- independent fresh-residual, source-charge, rounded-KKT, neutrality, energy,
  and dipole validation;
- exact 2-D and snake store-only allgathers plus a matched frozen-M1 exchange-
  only control, with full 22,050-slot bitwise validation and source/compiled-
  tree hashes;
- dual-path one-update PCG integration replacing only `gather_p`, with nested
  exchange timing and bitwise validation of the complete exported recurrence
  state;
- dual-path full-solve integration replacing all 43 active `gather_p` calls,
  with per-event direction/product traces, independent sparse reconstruction,
  fresh-residual and chemistry gates, and full provenance capture.
- three-path full-solve DSD-transfer batching with identical traffic in the
  split and batched exact arms, 43-event timing sums, deterministic Latin
  ordering, bitwise scientific parity, and sealed result provenance.
- six-cell reciprocal-geometry Gate E-A orchestration with geometry-specific
  ordered-f32 oracles, exact compile receipts, two-pass lazy-SDK artifact
  audits, a timer-free all-cells qualification barrier, a frozen 54-call
  ledger, timing-drift suppression, and fresh-process byte-exact result
  regeneration.

Both SDK 2.10.0 WSE-3 Fabric Simulator runs passed with zero device-versus-host
SpMV error, checksum `[-635.89501953125, 105.0]`, and 9,864 synchronized
simulated PE cycles for the measured kernel region. Host evidence pins frame 0
at 2,067 off-diagonal entries, a 2,074-edge trajectory union, a 2,061-edge
intersection, maximum union degree 66, and a maximum final-vector float32
residual of `1.9073486328125e-06`. See [RESULTS.md](RESULTS.md).

The frozen M1 binary also passed twice. The one-update diagnostic took 46,464
timestamped simulated PE cycles in both runs. The full solve took 43
synchronized updates, stopped the two RHSs at updates 41 and 43, performed six
and seven fresh-residual replacements, and took 1,185,126 timestamped simulated
PE cycles in both runs. Maximum charge error versus the f32-rounded KKT oracle
was `7.6741e-05 e`; neutrality error was `1.4194e-06 e`; scaled KKT backward
error was `3.8729e-06`. See [M1_RESULTS.md](M1_RESULTS.md).

The M2 host sizing study found that frame-zero `rtol=1e-5` is not uniformly
chemistry-gate safe across the trajectory.  At `rtol=2e-6`, all 64 host
arm/frame solves passed.  The device then replayed all frames 0--15 through one
loaded program with a host-computed linear predictor.  Both replications
returned the same 331 synchronized updates, 330/313 RHS updates, 60/50
refreshes, 9,548,166-cycle summed timestamp region, scientific record, and
auxiliary/charge hashes.  See [M2_RESULTS.md](M2_RESULTS.md).

The M3 exact 2-D allgather and matched allreduce control each passed twice with
bitwise-correct 210-slot vectors on every PE.  The exact arm routes 21,840
payload word-hops and took 6,888 timestamped cycles; the control routes 242,340
word-hops and took 5,894 cycles.  The 994-cycle negative result for the first
exact schedule shows that payload count alone is not a latency model.  See
[M3_EXCHANGE_COMPARISON.md](M3_EXCHANGE_COMPARISON.md).  The equal-payload
snake then took 25,455 cycles, 3.696x the 2-D arm.  That schedule-shape result
holds logical traffic fixed but still combines depth, message granularity,
task activation, and dynamic owner mapping.

M3 Gate B then ran matched one-update PCG control and exact-exchange paths in
two pairs, four fresh Fabric Simulator invocations total. Every pair was
bitwise identical across 26,145 f32 and 1,260 u32 exported slots per arm. The
control measured 46,632 end-to-end cycles, of which 5,935 were inside
`gather_p`; the exact arm measured 47,617 and 6,909 cycles. The exact route
reduced modeled one-update communication from 512,376 to 291,876 payload word-
hops (43.0348%) but added 985 end-to-end cycles (2.112%). That penalty is nine
cycles below the exchange-only 994-cycle delta. See
[M3_PCG_ONE_UPDATE_RESULT.md](M3_PCG_ONE_UPDATE_RESULT.md).

M3 Gate C then ran the complete frozen frame-zero solve through matched control
and exact-exchange paths in another two pairs/four fresh simulator invocations.
Every pair was bitwise identical across the compared final state and all 43
`p`/`Ap` traces; both pairs reproduced those records, and independent ordered
SpMV reconstruction had zero maximum `Ap` error. Both arms reproduced 41/43
RHS stop updates and six/seven residual replacements and passed every
independent residual and chemistry gate. The control measured 1,196,301
full-solve cycles and 255,162 summed `gather_p` envelope cycles; the exact arm
measured 1,237,495 and 295,883. Exact exchange therefore reduced modeled
communication from 13,343,702 to 3,862,202 payload word-hops (71.056%) while
adding 41,194 full-solve cycles (3.443%). See
[M3_PCG_FULL_SOLVE_RESULT.md](M3_PCG_FULL_SOLVE_RESULT.md).

M3 Gate D then compared allreduce control, split exact, and batched exact
full-solve paths in three deterministic Latin-order blocks, nine fresh SDK
2.10 Fabric Simulator invocations total. Every invocation passed bitwise
scientific parity and the independent chemistry gates. The split/batched sums
of all 43 `gather_p` envelopes were 316,480/264,837 cycles, so batching saved
51,643 cycles (16.317935% with split as denominator). Their full-solve totals
were 1,258,006/1,204,084, a 53,922-cycle (4.286307%) reduction. The
255,162-gather/1,196,215-solve control remained faster: batching recovered
84.221599%/87.265136% of the split-control deficits but remained 9,675/7,869
cycles above control. Both exact arms have exactly 3,862,202 modeled word-hops,
making this fixed-traffic DSD-transfer batching evidence rather than a
traffic-reduction result. See
[M3_DUAL_RHS_BATCHING_RESULT.md](M3_DUAL_RHS_BATCHING_RESULT.md).

Still required before a trajectory-performance or WSE-3 performance claim:

1. measure at least one full device trajectory control arm and on-PE predictor
   cost;
2. preregister and run a scaling/generalization gate over rectangle/system
   sizes and chemically distinct inputs, retaining fixed-traffic split versus
   batched comparisons;
3. establish repeated-run timing distributions and validate on physical WSE-3
   before a hardware claim.

The current baseline replicates 210 float32 values through allreduce. It is an
intentional M0 reference, not the proposed publishable communication kernel.
The completed M3 full-solve and batching evidence is limited to fixed CHO105
frame 0 and one frozen solver configuration on the SDK 2.10 Fabric Simulator.
Gate D's 15 x 7 batching arm and Gate E-A's six reciprocal rectangles improve
the split exact schedule at fixed traffic but do not beat the allreduce
control. This is not trajectory, system-size, chemistry-family, asymptotic,
energy, wall-clock, or physical WSE-3 evidence.
