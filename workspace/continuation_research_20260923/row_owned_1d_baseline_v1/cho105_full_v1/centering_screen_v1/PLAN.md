# One cold auxiliary RHS-centering falsifier

This is a known-method strengthening test, not a novelty claim. For fixed total
charge, adding a common constant to every electronegativity changes the energy
by a constant. In exact arithmetic the minimizing charge is unchanged. A
recent primary-source example explicitly centers electronegativities:
https://arxiv.org/html/2604.27910v1, section 2.4. Its model differs from ours.

Run exactly one complete CHO105 frame-0 cold auxiliary case. Keep the previously
qualified H32, Jacobi inverse, source-ordered sums, naive ordinary H, Neumaier
fresh H, update/refinement caps and all original charge acceptance tests. Change
only b_s to -(chi-c), with c obtained by the existing FP32 source-ordered sum
divided by 105. Keep original chi for the checkpoint denominator and gradient.
The centering sum, division and 105 subtractions are counted. No parameter sweep,
reference-derived shift, initial guess or best-iterate selection is permitted.

Store all events and endpoint bits. The solver cannot read reference charges.
Audit endpoint quality against the original H32 and source-H64 references in a
separate invocation. Initial audit is an endpoint and work-count screen, not
complete recurrence replay or a native prediction. The old uncentered result
is retained unchanged; no re-run is needed for this preliminary screen.

Promote only if original endpoint gates pass and total useful H is at least
10% lower than the existing 113-product cold auxiliary run. Otherwise archive
the outcome without native work. Passing this test still requires full saved
arithmetic replay and paired-traversal accounting before performance comparison.
The shift is represented in FP32 and its rounding may perturb the represented
RHS: original-problem validation therefore remains mandatory.

One local process, 110-second cooperative and 120-second external limit. No
VM operation, native execution, physical hardware or performance claim.
