# Experiment 017 primary-sham causal follow-up roadmap v1

Date: 2026-07-27  
Status: outcome-free three-part protocol frozen and independently verified

## Decision

The next Experiment 017 campaign must keep three questions separate:

| Design | Exact prospective matrix | Identified quantity |
|---|---:|---|
| S — restricted four-state mechanism | 70 × 2 payloads × 2 capacities × 4 states = 1,120 fixed-state cells | The registered fixed-route interaction and its capacity modulation |
| M — masked production intervention | 70 × 2 payloads × 2 capacities × 2 move arms × 2 conditions = 1,120 optimizer cells | Same-code, same-cap production behavior under exact A0 versus exact S0, with all other candidate routes held fixed |
| L — legacy-only comparator | 70 × 2 payloads × 2 capacities × 2 move arms = 560 new cells, paired with 560 newly rerun sham-enabled cells | Candidate-set augmentation from appending exact S0 to the full legacy neighborhood |

S is the mechanism experiment. M is required for any production-optimizer
main-versus-sham causal claim. L is an implementation/control experiment; it
does not identify pure main-route versus sham-route replacement because both
conditions contain the complete legacy main candidate set.

The three estimands must not be pooled. The new execution burden is 3,360
cells: 1,120 S, 1,120 M, 560 L, and 560 newly matched sham-enabled comparator
cells for L.

## Frozen artifacts

- Protocol file:
  `experiments/017_a2_critical_pair_development/primary_sham_causal_followup_protocol_v1.json`
  - file SHA-256:
    `709cebf2c09dbc6ed1770775a640d672033b561e1d6a959b2ff25d382ec1c203`
  - inner protocol SHA-256:
    `53056253217f70bc31e3141ab705bdaaafcac7ecefe96d549e3bf3458944b34e`
- Independent verification receipt:
  `experiments/017_a2_critical_pair_development/primary_sham_causal_followup_protocol_verification_v1.json`
  - file SHA-256:
    `f511cedccd7fd45a62c2b6f76d65dc8f52e66d4304b2199e1bd428508d883d9b`
  - inner verification record SHA-256:
    `d09f21966ec96d1f37514bd465ccf6aec960b3a3931f7b76762870173b3647da`
- Plan SHA-256 values:
  - S:
    `7fd15b808fbd3e1faa9c3735a49a33d67046b3e0c41b7d247fb1fd39b6e1a9f3`
  - M:
    `fa5f65e4025f6f628b69c4aead0e170b44dd0dc19ecc9c9f8b6d51cac862a251`
  - L:
    `1ed6774128e70a6f1d1ed776e31156dd3d7ab5f0f39291c8a8f653972d3c57ab`

The builder and verifier use only the Python standard library. The independent
verifier does not import the builder, compiler package, optimizer, solver, or a
producer contract. It reconstructs the sealed manifest, current 560-cell plan,
route trees, cell orders, plan hashes, structural predictions, masked-pair
identity, and custody records.

## Exact order and estimands

The order is deterministic:

- S ordinal:
  `16*member + 8*payload + 4*capacity + state`, with state order
  `II, S0I1, I0A1, S0A1`.
- M ordinal:
  `16*member + 8*payload + 4*capacity + 2*move_arm + condition`, with condition
  order `main-A0, sham-S0`.
- L ordinal:
  `8*member + 4*payload + 2*capacity + move_arm`, exactly matching the current
  560-cell sham-enabled order.

For S, the primary launched-batch interaction is
`B(S0A1)+B(II)-B(S0I1)-B(I0A1)`. The frozen predictions are:

- at capacity `p`: sham interaction `0`, main interaction `0`;
- at capacity `2p`: sham interaction `-2a`, main interaction `-(2a+c)`;
- capacity-modulated main-minus-sham contrast: `-c`.

For M, the route-level intervention is only exact A0 versus exact S0. The
initial II state, I0/I1/A1 routes, move arm, options, caps, certification, code,
and environment must be identical within a pair. The frozen predictions are:

- at `p`: A1 and A2 main-versus-sham scientific tuples are equal and both
  A2-minus-A1 batch deltas are `0`;
- at `2p`: A1 is equal at II, A2 main-minus-sham batches are `-c`, the main
  A2-minus-A1 delta is `-c`, and the sham delta is `0`;
- capacity-modulated main-minus-sham escape contrast: `-c`.

No directional result is preregistered for L. Report exact paired relations and
differences. The 160 legacy-alias cells form a negative implementation control:
their scientific tuple, final schedule/tree bytes, stop/cap status,
candidate-solve count, and ordered trial dispositions are expected to match.
Raw envelopes and certificate bytes need not match.

## Custody and overlap disclosure

Before this causal protocol was frozen, Campaign A retained eight original
sham-enabled sentinel shards at ordinals
`0, 1, 78, 79, 146, 147, 204, 205`. An older unretained ordinal-0 diagnostic
also ran. Therefore the correct disclosure is nine executions over eight unique
original-plan ordinals, with ordinal 0 executed twice.

The protocol binds Campaign A preflight, start, and completion file/record
hashes and independently verifies their lifecycle linkage. No S, M, or new L
outcome existed before this freeze, and no scientific values from the retained
sentinel shards were inspected while freezing this protocol.

An unrelated pytest process, PID 29784, was observed from local
`2026-07-27T17:40:30`; Campaign A ran from local `17:41:44` to `17:41:57`.
Consequently:

- Campaign A must not be described as uncontended;
- its administrative wall time and any throughput derived from it are
  ineligible;
- its exact-counter shards remain usable only under the existing local
  non-evidence policy;
- those shards are not eligible for the future same-source L or M causal pairs.

Preserve every existing shard and lifecycle receipt. Do not delete, replace, or
retrofit them.

## Immediate implementation sequence

1. Commit or externally timestamp the exact protocol and independent
   verification receipt before any new outcome-bearing execution.
2. Implement an S fixed-tree-only runner. It must reject candidate generation
   and joint search, reconstruct each bound tree, enforce the frozen solver
   limits, and write one immutable terminal shard per ordinal.
3. Implement one combined optimizer runner with explicit modes for:
   - the exact M masked A0/S0 neighborhoods;
   - the exact L legacy-only neighborhood;
   - the newly rerun matched sham-enabled neighborhood used by L.
4. Add independent dry-plan verifiers, shard verifiers, append-only campaign
   lifecycle drivers, and aggregators. Dry-plan and unit-test work must execute
   no optimizer cells.
5. Freeze the combined runner source closure, interpreter and package
   environment, thread variables, solver options, caps, and complete dry-plan
   hashes. Existing Campaign A closures cannot substitute for this closure.
6. Reserve an uncontended machine window. Before launch, record process
   inventory and thread-affinity settings; during execution, exclude any shard
   with an overlap deviation from timing claims while retaining it in the full
   denominator.
7. Execute bounded immutable ranges without outcome-based sentinel selection,
   success filtering, replacement, cap changes, or partial-pair inference.
8. Aggregate the complete denominator in this report order: S mechanism, M
   masked causal intervention, then L candidate augmentation.
9. Only after the local gates pass, freeze separate paired CSL/Fabric Simulator
   kernels and runtime correctness checks. Fabric or WSE-3 behavior and
   performance remain unverified at this stage.

## Required gates

- Every S quartet is complete, exact-tree reconstructed, optimal/certified, and
  uncapped before a universal structural claim.
- Every M main/sham pair is complete, certified, scientifically matched on
  earlier lexicographic fields, and uncensored before a production causal
  claim.
- Every L pair uses the same newly frozen code and environment. A candidate
  cap is right-censoring, never proof of a local optimum.
- All failures, caps, stop reasons, stage statuses, payload/capacity strata,
  core/all-70 strata, explicit/alias strata, and canonical-byte ties are
  retained and reported.
- Any failed gate narrows or withholds the affected claim; it does not trigger
  imputation, replacement, post-outcome thresholds, or cap increases.

## Current blockers

There is no blocker to the frozen protocol package itself. The execution
blockers are deliberate: the S runner, combined M/L/sham-enabled runner,
independent shard/aggregate verifiers, and their new source closures do not yet
exist. A clean uncontended execution window is also required for any timing
claim. No optimizer or solver cell was executed while constructing or verifying
this package.
