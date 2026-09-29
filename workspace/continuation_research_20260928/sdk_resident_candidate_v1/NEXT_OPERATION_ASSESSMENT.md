# Minimum useful next operation, 28 September

This assessment reads retained sources and timing records only. It does not
authorize or execute another compilation or runtime.

## Full 3000 cold solve: no credible complete window

The actual SDK-compensated runtime's first post-launch `final_input_bits` read
began at host elapsed 231.57251230899783 s and ended at 1641.4318665989995 s.
Thus the asynchronous cold two-H work plus that transfer waited
1409.8593542900016 s. Complete orchestration was 2542.9339586569986 s.
Source: `continuation_research_20260926/sdk_compensated_runtime_v1/retrieval-v1/retrieved/logs/runtime.stdout`
and `runtime.status.json` in that same logs directory.

Simple 57-H planning extrapolation gives 11.16 h of that work/wait component,
before resident scalar reductions. This is not a timing lower bound, native
convergence prediction, or measured new-candidate duration. Removing the
two-H readback histories can save substantial orchestration work, but it does
not remove the per-H compute cost. A complete cold solve is not a credible
operation for tonight's remaining time.

## The unchanged ABI28 binary cannot be turned into a short accepted solve

Its only scientific inputs are chi and diagonal inverse B. It starts q at zero,
has no configurable update cap, no checkpoint host return, and no warm-start
input. An external timeout would produce a failed partial run; it would not
qualify the controller or provide an independently accepted endpoint.

The smallest meaningful cold diagnostic is a separately compiled three-H
controller operation: Hp from the initial search vector, a forced explicit Hq
checkpoint after update one, and Hp from the restarted search. Retain all
existing scalar/neutrality checks and return a distinct diagnostic completion
reason. Independently replay actual initial p/Hp, updated q/explicit Hq and
restarted p/Hp, and inspect the returned scalar states. Do not inject target q.
Three-H compute planning is approximately 35.25 minutes before reductions and
readback, based on the measured two-H wait. Budget substantially more for a
bounded operation, compiler, retrieval and audit. This would qualify several
recurrence/callback paths and changed scalar arithmetic, not a full solve or a
publishable improvement.

For a complete 3000-row endpoint tonight, the only plausible current route is
a genuine adjacent-frame warm-start experiment that host screening predicts
will finish within a small H budget. That requires a fresh source/interface,
authentic previous-frame history, paid initial Hq and setup, unchanged
acceptance thresholds, and no target-frame q or exact-solution injection.
Previous history generation costs must be disclosed. A supplied CPU-generated
history yields a conditional warm-start native endpoint result, not an
autonomous on-device trajectory or an end-to-end speedup.

## Smaller data already present

- `wafer-qeq/data/generated/lammps-reaxff-cho105-exact-v1`: 105 atoms and 16 exact
  LAMMPS-exported QEq frames. This is a real smaller complete chemistry system.
- `wafer-qeq/data/generated/lammps-reaxff-cho-pentane-17-v1`: 17 atoms and 16
  frames, but the Hessian is analytical reconstruction, not the stronger exact
  exported provenance of CHO105.
- The existing 192-row fixture is the water3000 principal submatrix
  H[:192,:192], with 7180 entries. It is not a complete physical 192-atom system.
  Its q-prefix input is an arithmetic fixture, not a valid isolated-system
  charge solution.

Retained 192-row compensated evidence completed eight H calls and two wrapper
calls in 301.7702 s of simulator orchestration, with 34.9804 s compilation
(`continuation_research_20260910/native192_compensated_v1/RESULT.md`). A small
full-loop algebra regression is plausibly inexpensive, but this does not prove
the cost or correctness of a new complete QEq implementation. Porting ABI28 to
CHO105 requires generalizing its frozen dimensions/owner protocol or explicit
inactive-slot masking with the charge constraint defined over exactly 105
atoms. Merely padding to 192 and projecting over all 192 entries changes the
chemical optimization problem.

Recommendation: preserve the current compile-fit milestone. Prioritize a
well-supported causal warm-start endpoint if the separate host screen justifies
the full operation. Otherwise perform at most the informative three-H
controller diagnostic, and report it plainly as engineering progress. A
CHO105 controller regression is useful, but repeats a size already studied and
does not fix the missing large-system or publication evidence.

## Fixed-order SDK 500-PE capacity check

This was checked separately; the dense 500-PE conclusion was not transferred to
the SDK. The exact preserved seed-0 archive was SHA-256 verified against
`9e4e6fe842575d665a076c1224c48be7384d39d6e978bddf968ad860f76b0da1`.
For a 20-by-25 rectangle, each new column block is exactly the union of two
adjacent existing 40-by-25 column blocks. The ordering is unchanged. Live NNZ
counts add because their global column ranges are disjoint; live row maps were
unioned explicitly. Both layouts contain exactly 1,259,670 coefficients.

| Quantity | Existing 40x25 | Prospective fixed-order 20x25 |
| --- | ---: | ---: |
| PE count | 1000 | 500 |
| Local NNZ min / mean / max | 1142 / 1259.67 / 1380 | 2396 / 2519.34 / 2665 |
| Max NNZ / mean NNZ | 1.09553 | 1.05782 |
| Maximum nonempty local columns | 75 | 150 |
| Maximum nonempty local rows | 120 | 120 |
| Local input/output vector entries | 3 | 6 |
| Nine fixed-capacity matrix arrays, bytes/PE | 8976 | 17136 |

The prospective worst block is at (x=8,y=10). The matrix arrays alone grow by
8,160 B per PE under the current global-capacity allocation policy. Holding the
measured code and other buffers constant projects the previous 46,272 B maximum
to 54,432 B, exceeding the 48,128 B reserved ceiling by 6,304 B. Vector and
column-observation buffers would grow additionally. A compiled layout could
change code size, so 54,432 B is a declared-storage extrapolation, not an actual
link result or impossibility theorem for every SDK design.

Conclusion: a direct regular-grid shrink of the present retained SDK design is
not a credible tonight shortcut. It needs several kilobytes of additional code
or storage redesign before a fit hypothesis is plausible. Lower PE count alone
does not justify simulator-speedup expectations. No reorder search, candidate
derivation, compiler, or new simulator was run for this capacity check.
