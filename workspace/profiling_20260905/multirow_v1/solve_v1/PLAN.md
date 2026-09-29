# Matched full-control qualification at tighter tolerance

This plan precedes the new remote captures. It preserves the completed device_v1 probe campaign and the failed original-tolerance R3 host prediction.

## Question and comparison

Does grouping three consecutive CHO105 rows per PE change full-solver cycles relative to one row per PE when both use the same tighter stopping tolerance and pass the existing independent chemistry gates?

R1 uses 105 PEs on 15-by-7. R3 uses 35 PEs on 7-by-5. Both reuse the exact probe-qualified compiled control-only images. The kernel, two RHSs, source predictors, ordered ELL slots, precision, Jacobi preconditioner, buffer fills and reliability/audit logic are unchanged. The full gather still replicates 210 words per PE.

Full-solve settings are rtol=5e-6, atol=1e-7, maximum 128 updates, refresh interval 8 and total charge zero. Chemistry limits are unchanged, including scaled KKT backward error <=5e-6. This common tolerance was selected from the two predeclared host-pilot values (5e-6 and 1e-6); both passed, and 5e-6 is the less stringent tested value. It is not a general policy inferred for other systems.

The original rtol=1e-5 R3 trajectory remains a failure. The prior 781717-cycle R1 baseline uses a different source and tolerance. The primary denominator is the new R1 at the same requested tolerance as R3.

## Stages and stop rules

1. Authenticate package, old qualification and both complete postload compiled inventories. Check the same SDK container hash. No compiler call is planned.
2. Run one_update_control once for R1 and once for R3. Its intrinsic parameters remain max1, rtol0, atol1e-10, Q0. Validate complete row/scalar/trace/metadata state against the topology-aware FP32 one-update reference. This is a diagnostic, with no convergence or charge claim.
3. Only after both one-update captures pass, run full solves in R1,R3,R3,R1 order. Every capture uses a fresh simulator process and output directory. The two copied compiled trees are reused only while their exact inventories remain unchanged.
4. Preserve raw data before applying result gates. Require dynamic ordered state/trace checks, actual fresh residual criteria, independent FP64 KKT/charge/observable gates and valid physical-PE timing. A failed command or gate stops the controller without an automatic retry.
5. Retrieve to an exclusive local evidence directory, reconcile hashes, reapply all six gates, and independently review the result before claiming a gain or loss.

Every capture uses SdkRuntime with cmaddr=None. No physical-hardware endpoint, cleanup, scope expansion to another dataset or mutation of prior evidence is included.

## Timing and acceptance

Use the original whole-solve start/end boundary with W/H-specific physical-PE reference correction. H2D/D2H, simulator startup, host oracles and compilation are outside it. Nested gather timing excludes buffer preparation and other communication, so it is not a complete network-cost decomposition.

Two repeats per geometry must reproduce all non-timing raw fields and relative device timings. The host predicts stats [46,45,46,0,0,0,6,7] for both, but actual device checks must establish this. Equal counts do not imply identical FP32 trajectories. Charge differences across geometries are allowed only when both satisfy the same unchanged acceptance criteria.

Report cycles and R3-versus-R1 percentage using the matched R1 denominator. The ratio jointly includes local granularity, PE count, scalar grouping, load and reduction topology. No pure halo-route causality, generic SpMV baseline claim, broad scaling conclusion, energy result or publication novelty follows.

Next architecture work depends on these results: establish the multirow full-gather control before evaluating any same-ownership sparse halo. A slow R3 control can still be a valid halo baseline; it is not evidence that multirow mapping is universally beneficial or harmful.
