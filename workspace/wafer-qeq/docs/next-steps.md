# Immediate next steps

## Priority 1: freeze the replicated baseline

Select the project license, configure the repository author identity, and make
the initial commit containing experiments 000-006. Keep copied LAMMPS inputs,
the force field, generated NPZ data, compiler output, and raw simulator results
ignored pending redistribution review. Record the reviewed source commit next
to the already reported dataset, kernel, and result hashes.

## Priority 2: stress and adapt the single-PE result

The SDK 2.10 Fabric Simulator compiled the kernel and completed the eight-case
sweep on 2026-07-19. Seven required-convergence cases passed; the deliberate
`kappa ~= 10^4` stress case reached the exact allowed max-iteration status
without reconstructing charges. The next actions are:

1. Sweep `kappa` more densely between `10^2` and `10^4` to locate the f32
   convergence boundary.
2. Sweep tolerance and trajectory dynamics around the completed generated and
   ReaxFF-derived cold/previous/extrapolated simulator results.
3. Add an adaptive residual-probed predictor that can decline extrapolation.
4. Record maximum residual gap before replacement; the final-only gap is zero
   after the mandatory final refresh and is not discriminating.
5. Keep raw simulator logs under the ignored timestamped `results/` tree.

The initial result establishes viability through `N=32` and `kappa ~= 10^2`,
and exposes an f32 stagnation boundary by `kappa ~= 10^4`. It does not yet
establish chemistry-scale or multi-PE performance.

Experiment 004 establishes a 2.59x steady-state simulator-cycle speedup for
resident previous-frame auxiliary solutions on one generated 32-atom
trajectory. Experiment 005 repeats the protocol on a validated 17-atom
LAMMPS/ReaxFF sequence: previous-frame reuse reaches 1.81x and linear
extrapolation reaches 2.57x. The change in predictor ordering is evidence that
predictor choice is workload dependent, not a chemistry-general performance
claim.

## Priority 3: scale the chemistry experiment

Completed on 2026-07-19:

- The GPL-separated sibling exporter builds against the exact pinned LAMMPS
  commit and captures assembled sparse `H`, source starts/finals, and separate
  RHS counts without patching the upstream fix.
- Two full 105-atom CHO exports are byte-identical. A five-frame base-versus-
  exporter regression is charge-byte-identical, and the deterministic
  chemistry/source-evidence conversion passes independent KKT validation.

The 15-by-7 frame-zero sparse dual-SpMV and distributed PCG milestones compiled
and each passed twice on the SDK 2.10 WSE-3 Fabric Simulator. The full solve
reproduced 41/43 RHS stop updates and the same 1,185,126-cycle timestamped
region.  The host trajectory study then completed all four predictor arms at a
gate-safe tolerance.  Two full frames-0--15 device replications returned the
same 331 synchronized updates, 9,548,166-cycle sum, and full numerical record.
The exact 2-D exchange and matched frozen-M1 allreduce control also passed
twice.  Exact exchange cut source-counted payload word-hops by 90.988% but took
994 more implemented-path simulator cycles, so traffic alone is not the
latency model.  The equal-payload Hamiltonian snake then passed twice at 25,455
cycles, 3.696x the 2-D arm; schedule shape matters strongly even at fixed
logical traffic.  Gate B then replaced only `gather_p` in a dual-path,
one-update PCG diagnostic.  Two paired replications (four fresh simulator
invocations) were bitwise identical across 26,145 f32 and 1,260 u32 slots per
arm.  The control measured 46,632 end-to-end and 5,935 nested-gather cycles;
the exact route measured 47,617 and 6,909.  It therefore added 985 end-to-end
cycles (2.112%) while cutting modeled update traffic from 512,376 to 291,876
word-hops (43.0348%).  The exchange-only and integrated penalties differ by
only nine cycles (994 versus 985).  Gate C then carried the same substitution
through all 43 `gather_p` calls in the complete frame-zero solve.  Two more
paired replications were bitwise identical across the compared scientific
state and iteration traces.  The exact arm reduced modeled full-solve traffic
from 13,343,702 to 3,862,202 word-hops (71.056%) but increased the matched
timestamp from 1,196,301 to 1,237,495 cycles, a 41,194-cycle (3.443%) penalty.
Gate D then held the exact-route traffic fixed while comparing separate versus
batched transfers of the two RHS directions. Three deterministic Latin blocks
(nine fresh simulator invocations) passed bitwise parity and chemistry checks.
The split/batched sums of 43 `gather_p` envelopes were 316,480/264,837 cycles,
a 51,643-cycle (16.317935%) reduction; full-solve totals were
1,258,006/1,204,084, a 53,922-cycle (4.286307%) reduction. Against the
255,162-gather/1,196,215-solve control, batching recovered
84.221599%/87.265136% of the split-control deficits but remained 9,675/7,869
cycles slower. Both exact arms model 3,862,202 word-hops, so this is
fixed-traffic DSD-transfer batching evidence.
Gate E-A now completes the preregistration and local implementation for the
finite six-rectangle CHO105 orientation matrix. It explicitly does not use
replicated 210/420/840-atom payloads as chemistry scaling. No Gate E-A device
timing has been inspected; remote compile and timer-free qualification remain
pending.

The next actions are:

1. Transfer the validated source/test snapshot to the pinned SDK host, verify
   that no unrelated simulator job is active, and compile/audit all six
   geometry-specific images.
2. Run the mandatory 18 fresh timer-free C/S/B qualification invocations. If
   any geometry fails, abort Gate E-A v1 without retaining a rescued subset.
3. Only after all six cells qualify, execute and verify the frozen 54-call
   retained ledger, then seal its complete artifact manifest. Treat timing
   instability as inconclusive rather than converting it to pass/fail.
4. Add finer sparse on-device phase timing or a packet-granularity control to
   explain the remaining batched-versus-allreduce deficit without using host
   wall-clock timing as a simulator-cycle endpoint.
5. Run a full cold or previous-state device control and timestamp an on-PE
   predictor so M2 can report a matched trajectory-cycle comparison.
6. Implement and compare a verified matrix-free coefficient reconstruction,
   then add at least one chemically distinct reactive trajectory after force-
   field and redistribution review.
7. Compare cold, previous, linear, LAMMPS-native higher-order, and adaptive
   residual-gated predictors across timestep, temperature, and tolerance.

The 17-atom C5H12 fixture remains the completed single-PE feasibility dataset.
The 105-atom CHO workload is a source-exact multi-PE systems target, but it is
still one trajectory, one seed, one tolerance, and no physical WSE-3 run.  The
new Gate C evidence covers frame zero and one frozen full solve only; its
71.056% modeled traffic reduction accompanied a 3.443% simulator-cycle
penalty. Gate D shows a 16.317935% gather-sum and 4.286307% full-solve
improvement for batched versus split exact DSD transfer at identical modeled
traffic, but the batched arm remains slower than control. Both gates are fixed
CHO105 frame-zero, 15-by-7 SDK 2.10 Fabric Simulator evidence only, not
trajectory, scaling, energy, wall-clock, or physical WSE-3 performance.

## Priority 4: secure hardware and domain collaborators

Use the replicated chemistry result to request physical WSE-3 access from
Cerebras or an academic site. In parallel, recruit a ReaxFF or fourth-
generation MLIP collaborator to review force-field semantics and select a
chemically meaningful reactive flagship.
