# Completed auxiliary phase extension

The saved-event ledger passed in one bounded local execution. Eighteen tiny
counter/grammar tests passed beforehand. All 20 accepted frame records and 320
event metadata records were bound to the previously successful independent
audit. No numerical arrays, solver modules, matrix products, reference solves,
trajectories, compiler, simulator or network operation was executed.

| Window | Ordinary H | Accurate H | Logical scalar sums | Prospective packed SUM phases |
|---|---:|---:|---:|---:|
| Startup, 997-1000 | 454 | 28 | 1,044 | 984 |
| Evaluation, 1001-1016 | 1,078 | 112 | 2,700 | 2,460 |
| Complete, 997-1016 | 1,532 | 140 | 3,744 | 3,444 |

The complete schedule contains 3,204 one-lane, 180 two-lane and 60 three-lane
phases. Each frame saves 15 phases: six initialization pairings, three
reconstruction pairings, and two saved phases at each of three common charge
checks. Four fresh auxiliary residual reductions per frame remain paid.
All 40 rejected charge checks remain paid. Forty commit summaries overlap
their nested residual/solve events and add no duplicate SUM or H work.

The old linear-q and hybrid ledger was read, not rerun. It reports 8,112 and
4,943 phases respectively. This new ledger does not qualify those phases as
observed native calls, and does not establish endpoint behavior under a new
native arithmetic association.

## Algebraic decision frontier

Let Ch be a common modeled ordinary-H cost, Caccurate a common modeled accurate-H
cost, and Csum a common modeled packed-phase cost. Each method also has V for
unpriced vector/history work, barriers, guards, setup/residency and other costs.
The complete-window differences are:

- Hybrid minus linear-q: 181 Ch - 33 Caccurate - 3,169 Csum + Vhybrid - Vlinear.
- Auxiliary minus linear-q: 704 Ch + 20 Caccurate - 4,668 Csum + Vaux - Vlinear.
- Auxiliary minus hybrid: 523 Ch + 53 Caccurate - 1,499 Csum + Vaux - Vhybrid.

A negative difference favors the first method under these modeling assumptions.
No component cost was measured or substituted in this analysis. Constant costs
across frames and input types are simplifying assumptions: especially compensated
arithmetic may have input-dependent cost. Use matched full-3000 cost ranges or
event-specific costs when available. Equal Csum also ignores payload-width
differences; the auxiliary term can instead be written
3,204 Csum1 + 180 Csum2 + 60 Csum3. None of these expressions is a speedup.

An important implication is that making accurate H cheaper can change the
preferred solver. Linear-q uses more accurate products than hybrid, while hybrid
uses more ordinary products. Therefore a faster checkpoint cannot automatically
be credited as evidence that hybrid is the best application formulation.
Competitors must receive the same improved operator and endpoint opportunity.

## Report wording correction

The frozen generated `result-v1/LEDGER.md` inherits the old catalog's description
that reconstruction follows auxiliary solves returning `SOURCE_TARGET`. For this
reliable-auxiliary source the corresponding status is `INNER_CANDIDATE`.
The new ledger validates that actual status at every solve. Reconstruction occurs
after both initial solves, or after the sequential residual/refinement work and
commits of a correction round. The dependency on available s/t is unchanged.
This copied description does not change any count, status test or packing rule.
The original generated result and frozen code have been preserved.

## Evidence

- `result-v1/result.json`: SHA256
  `232502b393b752e66acf60394164788b36896543a869ac3698a647121c564b0c`.
- Frozen generator `ledger.py`: SHA256
  `290af2511ad8cdaed97981849dcf5340b13f4c037ad05a1e9f0fcbb3dcd98bc4`.
- `tests-v1/result.json`: one child, exit 0, known terminated; 18 tests passed.
- `execution-v1/result.json`: one child, exit 0, known terminated; 0.4453 seconds
  wall and 0.3125 seconds CPU under the 120-second watchdog. These are operational
  accounting values, not algorithm performance.

The record derives a prospective successful-path schedule under the same
macro-operation boundaries as the existing ledger. It does not minimize across
all possible schedules. Distributed numerical guards, native reduction
association and failure-path semantics remain outside this qualification.
