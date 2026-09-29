# Experiment 017 WSE-3 contract repair addendum v1

Date: 2026-07-27  
Status: planning-only repair proposal; does not amend, freeze, or activate the
existing hardware draft or simulator-to-WSE-3 ladder

## Decision

The current E17-L0-to-L12 ladder has a sound claim hierarchy but the physical
contract is not executable. Before target qualification, replace the
ambiguous draft with one versioned hardware package that fixes the arm
universe, chemistry population, timed region, transfer comparator, statistical
model, blind custody, and facility cleanup semantics.

The 14-file local causal package is not a hardware package and cannot authorize
CSL, Fabric, or physical WSE-3 execution.

## Exact arm universe

Use one four-arm universe throughout qualification, calibration, retained
execution, and model reporting:

- `C`: strongest qualified SDK/global-collective complete-QEq baseline;
- `P`: best qualified exact planar implementation;
- `G`: graph-selective sparse dual-RHS exchange; and
- `A`: frozen model-selected hybrid.

All retained blocks are complete four-arm blocks. The primary speed estimand
uses the prespecified `C/A` subset, while `P/G` remain mandatory controls and
belong to the explicitly defined model population. A missing or invalid arm
invalidates the complete four-arm block for four-arm/model analyses and its
`C/A` pair for the primary speed analysis according to one rule frozen before
retained execution.

## Chemistry population

Reuse the existing chemistry hierarchy rather than inventing hardware cases:

- roots: CHO, ZnOH, and RDX;
- sizes: S0 and paired larger S1;
- seeds: 0-1 development, 2 validation, 3-4 blind; and
- one fixed contiguous 16-frame device sequence per trajectory group.

This produces 12 blind groups:

```text
3 roots × 2 sizes × 2 blind seeds = 12 groups
```

Define `K_speed` as the six blind S1 groups. Every member must carry
`larger_case=true`. Define `K_fidelity` as all 12 blind S0/S1 groups. The
literal `K_speed × {C,A}` population supplies exactly 12 matched model cells,
but it is only a mathematical minimum and cannot support a convincing scaling
claim.

## Minimum qualification and retained matrices

| Stage | Exact minimum |
| --- | ---: |
| E17-L10a untimed target qualification | 12 blind groups × 4 arms × 2 fresh untimed loaded sessions = 96 sessions; all 16 frames execute and the two sessions have identical authenticated readback |
| L10a structural controls | line, branch, congested, six frozen zero-edge/local-only controls, known-cycle timer control, and empty-kernel control |
| E17-L10b disjoint calibration | validation seed 2 on a calibration-only third size `S_cal`: 3 roots × 4 arms × 10 complete order-balanced blocks = 120 sessions |
| Literal retained speed minimum | 6 blind S1 groups × 30 complete C/A paired blocks = 360 fresh sessions |
| Conference-defensible retained matrix | 12 blind S0/S1 groups × 4 arms × 30 complete blocks = 1,440 fresh sessions |
| Three-size scaling matrix | 18 blind groups × 4 arms × 30 complete blocks = 2,160 fresh sessions |

The 20-block alternative is allowed only if its exact denominator and
justification are externally sealed before retained timing. Without `S_cal`,
L10b may use S0 only if retained timing is narrowed to S1 and no retained
scaling claim is made.

## Timed-region contract

The primary endpoint is loaded-kernel wall time for the complete 16-frame QEq
sequence. The final contract must define exact begin/end events and classify
each of the following as included in the primary interval, a separately
reported required overhead, or excluded:

- model/selector evaluation;
- schedule construction and validation;
- patching or rebuilding;
- host-to-device upload;
- program load and warmup;
- the complete per-frame QEq solve;
- device-to-host readback; and
- teardown.

Record the same-interval device cycles separately. Also record end-to-end
application time and every schedule-management component. Simulator host wall
time is administrative and cannot substitute for a device endpoint.

## Required session record

Every session binds:

- site, machine, allocation, WSE generation, usable fabric, SDK, compiler,
  runtime, firmware, clocks, host, queue, and exclusivity;
- source, chemistry input, binary, IR, placement, route, schedule, selector,
  and analysis hashes;
- case, arm, block, order, session, warmup, and invalidation identities;
- complete-QEq loaded wall time, corresponding device cycles, end-to-end time,
  and management overheads;
- iteration and stop counts, SpMVs, reductions, messages, payload bytes,
  word-hops, and documented stall/backpressure counters; and
- per-frame status/trace, immutable input/program readback, nonfinite checks,
  both residuals, neutrality, scaled KKT error, charge error, QEq energy, and
  selected force/observable checks.

Power or energy is recorded only when the facility exposes a validated direct
measurement with frozen sampling semantics.

## Simulator-to-target transfer comparator

Implement a standalone versioned comparator that requires:

1. exact input, precision, tolerance, preconditioner, iteration cap, stopping,
   and initialization identity;
2. source/IR/route/placement/resource semantic equivalence and at least 30%
   authenticated headroom for every applicable finite resource;
3. exact integer schedule, message, status, and trace agreement;
4. a frozen bitwise or ULP policy for floating-point outputs;
5. identical iteration/stopping behavior or an explicit failed-transfer
   disposition;
6. validated timer and cycle-counter semantics;
7. sign concordance, arm ranking, crossover agreement, and per-endpoint error
   only for commensurate measurements; and
8. one retained deviation receipt for every target-specific change.

Keep two performance-model gates distinct:

- simulator-to-device cycle error at most 10% on a commensurate cycle
  interval; and
- upper 95% confidence limit for complete-time MAPE at most 15%, with lower
  95% Spearman confidence limit at least 0.90.

Do not recalibrate after any retained hardware outcome is inspected.

## Required contract repairs

1. Define `K_speed`, `K_fidelity`, the four-arm block, and the exact model arm
   set in machine-readable form.
2. Import exact chemistry group IDs, split roles, frame hashes, and
   qualification receipts.
3. Resolve the calibration-size conflict using `S_cal` or explicitly narrow
   retained claims to S1.
4. Freeze primary and secondary interval boundaries.
5. Make model endpoints descriptive after primary-speed failure, unless a
   separately multiplicity-controlled model campaign is frozen prospectively.
6. Correct the terminal order to: close the E17-L11 ledger, make one complete
   blind release, run the frozen primary analysis, then independently
   regenerate and seal E17-L12.
7. Implement schemas and fail-closed tools for target inventory/deviations,
   schedule generation/verification, L10a, L10b, blind supervision, hardware
   shards, transfer comparison, bootstrap/multiplicity analysis, and package
   sealing.
8. Define an operator-approved scheduler/job cancellation and clean-session
   proof when Appliance Mode does not expose local cgroup/pidfd custody.

## Stop rules

- Any prospective arm/group failure stops E17-L10a; do not drop the arm or
  group.
- No retained timing begins before disjoint L10b, the final external seal, and
  blind-custody activation.
- Fewer complete blocks than the frozen denominator fails E17-L11.
- Failure of the speed gate prevents a physical speedup claim.
- Failure of transfer fidelity prevents simulator-guided hardware attribution.
- Lack of direct validated energy measurement prevents an energy claim.
