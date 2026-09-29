# Reliable auxiliary control reaches the same charge gates

11 September 2026. One fixed local candidate operation and one independent
saved-output audit completed. Both returned exit 0 with known termination.
No VM, compiler, simulator, new reference solve, cleanup, or physical run was used.
Earlier reports, presentations, source and evidence remain unchanged.

## Main finding

The conventional pure-auxiliary iterative-refinement control passes the common
online and independent offline charge gates on all twenty water3000 frames.
Projected q correction is therefore not necessary for accuracy on this inspected
window. This fills the missing same-quality comparator; it does not establish
a new algorithm, faster device execution, or a publishable advantage.

Every frame required two refinement rounds under the prospectively fixed policy.
The initial charge check and first correction check both failed, and the second
correction check passed. All forty rejected checks and all eighty correction
solves are included in the cost. No cap, breakdown, false online acceptance,
history-chain failure, or scientific restart occurred.

Maximum independent endpoint values across twenty frames:

- Projected relative residual: 4.1503583e-7 (gate 1e-6).
- Maximum absolute per-atom charge error: 4.5661225e-7 e (gate 1e-6 e).
- Scaled neutrality: 5.7911592e-9 (gate 2^-24).
- The separate historical absolute-neutrality gate of 1e-10 fails on all twenty
  endpoints. It was not silently substituted for the current common gate.

## Same-quality operation comparison

Full sequence, including all four startup frames:

| Method | Ordinary CSR H | Canonical Kahan H | Total H | Logical scalar reductions |
|---|---:|---:|---:|---:|
| Linear-q | 828 | 120 | 948 | 9,200 |
| Auxiliary-seeded projected correction (hybrid) | 1,009 | 87 | 1,096 | 5,547 |
| Reliable pure auxiliary | 1,532 | 140 | 1,672 | 3,744 |

| Window | Linear-q H / reductions | Hybrid H / reductions | Reliable auxiliary H / reductions |
|---|---:|---:|---:|
| Startup, steps 997–1000 | 203 / 1,974 | 362 / 1,414 | 482 / 1,044 |
| Evaluation, steps 1001–1016 | 745 / 7,226 | 734 / 4,133 | 1,190 / 2,700 |
| Full, steps 997–1016 | 948 / 9,200 | 1,096 / 5,547 | 1,672 / 3,744 |

The hybrid uses 34.45% fewer H applications and 48.16% more logical scalar
reductions than this reliable auxiliary policy over the full sequence. It uses
fewer of both H types; the pure-auxiliary method uses fewer logical reductions.
Neither dominates all recorded work dimensions. Ordinary and compensated H
products have different costs, and logical reductions are not packed native
communication phases. These percentages are not runtime speedups.

The independent audit reconstructs all auxiliary, checkpoint and history costs.
The root's separate JSON-only comparison also verifies H/reduction identities.
The producer's 1,412 completed Krylov updates plus 120 invocations account for
1,532 ordinary H products. Eighty fresh auxiliary Kahan products plus sixty
charge checks account for 140 compensated products. Instrumentation copies and
audit products remain separate from solver operations.

## Research decision

Retain the reliable auxiliary method as an accepted comparator. The accuracy
case for projected correction alone is now weaker. The architectural question
is whether its lower H workload compensates for its additional reductions at
the same accepted-charge criteria. Linear-q remains the lower-H reference.

The next bounded implementation target is the shared checkpoint's native
reduction association and endpoint requalification, followed by accepted-solve
simulator timing if qualification passes. Extend the existing packing ledger
only for the new auxiliary arm; do not repeat completed ledgers or the ordered
native-Hq gate. Do not multiply old 192-row microkernel timings by these full
water3000 operation counts. No new tolerance sweep follows this result.

This is one conventional policy on one repeatedly inspected prescribed-MD
development window. It is not an optimized auxiliary lower bound or held-out
generalization. Candidate charges do not drive the MD trajectory. These gates
do not establish force/energy accuracy, chemical necessity of Kahan, or hardware
performance. A measured accepted-solve advantage is still missing.

## Reproduction and closure

Thirty-seven final synthetic groups passed: 13 kernel, 10 driver, 10 independent
audit, and 4 root integration groups. A prelaunch partial-numerical-failure
accounting defect was corrected; earlier mock-test captures remain preserved.
PLAN.md and FREEZE.json bind the final policy/source before actual computation.

The candidate outer operation took 19.7398512 wall / 19.046875 CPU seconds;
independent audit 8.2414256 wall / 7.984375 CPU seconds, both within 180-second
bounds. These are host execution/custody observations, not performance results.
Candidate sampled RSS was 87,740,416 bytes and sampled output 98,204,739 bytes.
The auditor separately replayed 1,812 H products, including 80 saved-reference
equation checks; it performed zero candidate or reference solves.

Evidence identities (SHA-256):

- Candidate: `d2c28515e95651a7beaee14824953c539dbd6f3b72ebb482f07d8e15cf49ebb7`.
- Candidate outer: `65367587da22d5c5c68fbda1069e08bf791bd5799d5f73d43f5f60db8e79d3ee`.
- Independent audit: `2378772f7f6c54965b72d8b768cf421879188862bf8486dedc81882e3dd0ac7f`.
- Audit outer: `2e1a3ad6fdb66cfde65c7dc5a1ca98cbd3208bae2b623c11d5010306d681b1ef`.
- Qualified three-way comparison: `fc9620dbf245341d2f252f2718fbe0f05ea2c9f9a14dc9b00cc9cbf7a3bbe2ed`.

No process from this local unit remains active according to its termination
receipts. The VM was not inspected or shut down; no global-idle claim is made.
