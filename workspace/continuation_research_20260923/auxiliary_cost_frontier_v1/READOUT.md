# The auxiliary solver is still an open comparator

The saved evidence does not establish which complete native solver is fastest.
There is a matched 3,000-row SpMV pair, but no independently qualified scalar
SUM timing on its 40-by-25 mapping. The older 8-by-8 reduction measurements
cannot supply that missing cost.

## What the existing evidence can quantify

The ordinary and compensated saved-q55 operator intervals are 242,147 and
345,282 simulator cycles. Applying these as **illustrative cost proxies** to
the historical twenty-frame ledger gives:

| Historical method | Ordinary H | Accurate H | Packed SUM phases | H-only proxy cycles |
|---|---:|---:|---:|---:|
| Projected linear-q | 828 | 120 | 8,112 | 241,931,556 |
| Auxiliary-seeded projected hybrid | 1,009 | 87 | 4,943 | 274,365,857 |
| Reliable pure auxiliary | 1,532 | 140 | 3,444 | 419,308,684 |

If every SUM phase costs the same S and omitted cost differences are zero,
the lowest-cost choice changes at these boundaries:

- Below **10,234.87 cycles/SUM**: projected linear-q.
- Between **10,234.87 and 96,693.01 cycles/SUM**: hybrid.
- Above **96,693.01 cycles/SUM**: pure auxiliary.

Pure auxiliary crosses linear-q at 37,998.53 cycles/SUM, but hybrid is cheaper
there. Comparing only two methods would therefore suggest the wrong next port.

These are scenario boundaries, not measured solve times or speedups. The
historical trajectories used host CSR and full-row Kahan arithmetic; the
measured operator pair uses 2D SDK arithmetic with directional compensation.
Native substitutions can change the trajectories. All frames come from the
already-inspected 997–1016 development window, with temporal histories; this
is not a prediction for the current cold-start solver.

## Widths and missing costs matter

Reconstructing the saved phase catalog gives auxiliary minus linear-q:

`177,377,128 - 3940*S1 - 668*S2 - 60*S3 + deltaV`.

Auxiliary minus hybrid is:

`144,942,827 - 1222*S1 - 250*S2 - 27*S3 + deltaV`.

Here S1/S2/S3 are one-/two-/three-lane SUM costs; deltaV includes differences
in local vectors, histories, guards, barriers and setup. There is no measured
finite bound on deltaV. Assuming equal omitted costs is not justified merely
because both methods use the same machine. Input-dependent H cost and changed
native trajectories also require later validation.

## Next decision

The most informative missing measurement is the **1/2/3-lane native SUM cost
on 40-by-25 using the intended resident collective**, with separately visible
projection and guard work. Do this before an auxiliary-solver rewrite.
If the measured costs put projected solving at a disadvantage, test the
existing hybrid first; pure auxiliary has the higher break-even threshold.
Every comparator must receive the same optimized H kernels and endpoint gates.

Neither auxiliary superiority nor projected superiority is established.
An independently accepted native full solve remains a prerequisite for an
application-level performance claim.

The calculation ran once in 0.098 seconds under a 120-second watchdog;
six small tests passed. No solver, matrix product, scientific array, compiler,
SDK or network operation ran. The operational duration is not a performance
measurement. `result-v1/result.json` contains exact source hashes, three
historical windows, all calculations and limitations; `analyze.py` reproduces
them into a fresh output directory. The longer generated report retains the
full source list. This short readout makes no changes to preserved evidence.
