# Research decision note: preconditioning is established prior art

28 September 2026, approximately15:38UTC. Root read the primary-source search
extracts below while local runtime-audit preparation continued. Direct full-PDF
opening failed for both papers, so this is an extract-level check, not a claim
to have reread the complete papers. No experiment or numerical result is added.

[O'Hearn, Alperen and Aktulga, ICS2019](https://par.nsf.gov/servlets/purl/10110353)
already use sparse approximate-inverse preconditioning for QEq in PuReMD, with
distributed construction and pipelined CG. Their indexed numerical-results
section examines preconditioner longevity and explicitly charges construction
and application. It reports usefulness over tens to hundreds of MD steps and
uses a250-step reconstruction interval for its evaluations. Water and silica
systems span thousands to millions of atoms. Therefore neither fewer QEq
iterations, preconditioner reuse, nor replacing a sequential preconditioner with
sparse products is a new contribution by itself. Our current cold single-frame
FSAI screen is much narrower than this evidence base; its55-to11 update result
does not establish a competitive end-to-end implementation.

[Laut, Borrell and Casas, HPDC2024](https://upcommons.upc.edu/bitstream/2117/419540/1/GFSAI___HPDC24___Camera_Ready.pdf)
already incorporate architecture-dependent locality and coalescence into FSAI
sparsity patterns, evaluating47matrices on NVIDIA and AMD GPUs. Thus a generic
claim that the preconditioner should be architecture-aware is also insufficient.
Our factor is presently selected by fixed numerical coupling strength; its
measured host iteration reduction is not a new mesh-aware selection mechanism.

Decision: preserve the fixed FSAI result as a feasibility signal, not a paper
claim. Do not promote it to a native run after its declared short-run gate
failed, or conceal its24additional factor products and setup. A later candidate
would need a separately declared hypothesis and unchanged accuracy requirements.

Potential distinct question, still unproved: can a mesh-constrained factor
pattern and routing schedule jointly reduce *total cycles to an accepted
charge solution*, accounting for factor construction/transfer, extra factor
products, global reductions, code+data memory and checkpoint/restart costs?
An attractive iteration count or lower word volume alone cannot answer it.
Necessary controls include the strongest feasible accurate SDK-derived solver,
the same standard FSAI construction without mesh constraints, and honest setup
and reuse accounting. Multiple sizes and chemically distinct systems are still
missing. Simulation-only evidence must be labelled as such.

Tonight's CHO105 complete-controller regression addresses correctness and
lifecycle. Even a clean pass is neither the3000-row scaling target nor evidence
that this proposed research question has been answered.
