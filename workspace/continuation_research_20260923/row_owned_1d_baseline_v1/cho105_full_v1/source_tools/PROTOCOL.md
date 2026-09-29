# Complete CHO105, fixed 7x5 source port

Use complete frozen frame0, identity atom order, 35 owners and three consecutive
rows per owner. The frame has 4,239 represented nonzeros and maximum three-row
capacity196. No principal submatrix, synthetic size scaling or reference charge
enters the solver. The dataset remains local-only pending redistribution review.

ABI5 retains the frozen strict P2 recurrence. ABI6 retains the frozen known
constraint-residual-update recurrence, with no inner Euclidean projections.
Both keep P2 initial and checkpoint projections, period16, cap200, Hcap400,
online5e-7 and independent residual/charge1e-6 plus neutrality2^-24. They share
identical exact-copy gather and naive-Hp/Neumaier-Hq code. All per-H validation,
replica scans, zero fills, census/error checks and progress markers are retained.

The transformation is an exact reversible list of geometry anchors. Phase24/25,
24-word status arrays and other ABI constants are unchanged. Layout declares
35 complete matrix modules; every rendered CSR bit roundtrips to the exact
FP32 cast of the full105 matrix. Identity ordering is used for both arms.

The local reduction primitive follows (a0+a1)+a2, then row x6,x0..x5, then
column y4,y0..y3. Its tests compare that association to a scalar explicit-FP32
oracle. Gather tests use the existing atomic-copy/callback-order model for
two epochs on all35 owners; they do not emulate router flits or native code.

This is source preparation only. A new compiler fit/ELF-initializer gate and
native cold-solve protocol plus independent terminal endpoint audit are still
required. Smaller source work does not establish a native runtime bound,
speedup, broad chemistry generality or a new solver contribution.
