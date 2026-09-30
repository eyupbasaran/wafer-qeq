# Unequal stopping opportunities limit the MINRES comparison

This is a post-campaign source/JSON review, not a tuned solver run or a new
performance measurement. All numerical acceptance and stored timings remain
unchanged. No matrix product or candidate solve is performed by this review.

All108 MINRES endpoints stop via the periodic FP32 gate; none returns through
SciPy's own termination (`library_info` is null because the accepted callback
interrupts it). Water has57 runs at48 updates and3 at64; all48 CHO runs take48.
The immediately preceding saved checks fail the residual threshold: water
eta ranges8.8368466e-7 to5.7965012e-6, CHO1.7424649e-6 to1.5031956e-5.
This does not reveal the earliest acceptable intervening iterate.

The exact source distinction matters:

- FSAI/PCG can request a paid actual checkpoint at each16th update **or** when
  its recursive residual estimate indicates a candidate, plus the iteration cap.
- The MINRES wrapper requests one every16 updates and on library return. It
  has no analogous intermediate projected-residual candidate trigger.
- MINRES also resets the KKT multiplier to zero on each frame while predicting
  q from its own accepted history. The effect of that choice is unmeasured.

Therefore the registered total-cost result compares two specified instrumented
implementations with the same final numerical gates, **not the same opportunity
to stop**. The reported20.96%/15.23% median savings are supported as measured,
but cannot be attributed solely to factor quality or algorithmic efficiency.
The rtol1e-10 setting was not itself reached as a library stopping decision in
these108 runs; changing it could nevertheless change when the library returns
and the wrapper tests acceptance. Neither a counterfactual runtime nor a
checkpoint-overhead correction is measured. Do not subtract guessed iterations
or announce an adjusted speedup.

The stronger comparison that remains missing should prospectively specify
comparable acceptance opportunities, account for their exact costs, and fix a
defensible warm-start policy for all KKT variables. It must preserve independent
charge/residual/neutrality gates, report every result, and allocate comparable
tuning budgets across controls. No such run is admitted in the remaining window.

This finding narrows the control interpretation; it does not invalidate the
accepted endpoints, change the earlier matched Jacobi construction experiment,
prove that a revised MINRES would win, or resolve publication readiness.
