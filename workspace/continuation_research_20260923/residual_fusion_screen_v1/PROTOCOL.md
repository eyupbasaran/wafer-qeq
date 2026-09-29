# Fixed local residual-fusion screen

Question: after the existing directional Neumaier partial products, does including the known electronegativity vector in the owner accumulator improve projected checkpoint-gradient accuracy relative to rounding Hq first?

Use the existing frozen q48, q54, q55 inputs and represented frame997 H32, with all four previously fixed north/south and ascending/descending model groupings. Compare exactly three gradient paths: rounded Hq then FP32 chi addition; owner accumulator initialized with chi; owner initialized with FP32(chi - FP32mean(chi)). The last path changes only the constant gauge in exact arithmetic, but its subtraction rounding is included in the measured error. The gauge uses the input chi alone, never a reference charge, exact Hq, or fitted scalar.

All arms reuse identical local partials. Compare each projected gradient against FP64 P(H32 q + chi), normalized by norm(P chi). Also report the residual proxy norm and original frozen endpoint gates. The audit uses host FP64 projection/norm; device projection, stopping and full-solver convergence remain untested. This is a local feasibility screen, not a native prediction, speed claim, accuracy proof, or new numerical method.

Freeze this protocol, run.py and test_run.py in an exclusive intent before computing model products. One120-second outer process with a105-second cooperative cap; fixed36 outputs, all preserved, no retries or post-outcome tuning. No network/SDK/compiler and no prior evidence modifications. No existing numerical gate is changed.
