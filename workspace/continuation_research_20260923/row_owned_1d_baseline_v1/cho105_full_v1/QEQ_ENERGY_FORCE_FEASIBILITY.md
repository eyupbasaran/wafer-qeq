# Saved-endpoint energy and force sensitivity: feasible, limited scope

## Decision

The current dimensionless online stationarity limit, `||P(Hq+chi)||/||Pchi|| <= 5e-7`, is a numerical engineering contract. We have not calibrated it against a physical observable. It cannot currently be called either physically necessary or excessively strict. The original exporter used a different solver tolerance, `1e-12`; that setting also does not establish physical necessity. Preserve every existing gate and acceptance decision.

A bounded saved-only calculation can establish **errors in the original exported QEq objective and its frozen-charge coordinate gradient**. It cannot establish full ReaxFF force accuracy, a total potential-energy surface, charge-response forces, MD stability, energy drift or a suitable production tolerance.

The iQEq study evaluates charge and force accuracy as functions of iteration/tolerance and then checks an NVE trajectory. It uses Gaussian/Ewald electrostatics and learned, environment-dependent electronegativities in a 4G-HDNNP, with additional force-response equations. Its numerical tolerances cannot be imported into our fixed-type, tapered ReaxFF QEq model. Relevant sections are II.2 and III.2–III.3: [Kocer et al., iQEq](https://arxiv.org/html/2502.07907v2).

## Exact available inputs

- `wafer-qeq/data/generated/lammps-reaxff-cho105-exact-v1/{manifest.json,arrays.npz,source-evidence.npz}` pins all 16 complete 105-atom frames. Archive SHAs are `1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83` and `9f11bf576310804b3456802f37249a2e504bcb299e47447d96686a48f0d6df74`.
- The source archive records per-atom chi, eta and gamma, exact half-edge values/displacements/endpoint tags, and both cutoffs. Positions, cell and periodic flags are in the main archive. Thus a missing standalone force-field file is not a parameter blocker. The manifest identifies LAMMPS commit `c4fe7a5bcf91f6b1ee634b1f79c55d671fa0badf`, the force-field SHA and units. Redistribution remains local-only pending review.
- `wafer-qeq/src/waferqeq/reaxff_qeq.py:89` defines the taper; lines 184–201 define the shielded pair kernel. `waferqeq-lammps-export/src/REAXFF/fix_qeq_reaxff_export.cpp:202` records `x[j]-x[i]`, reversing both tags and displacement when canonicalizing. `wafer-qeq/src/waferqeq/lammps_export.py:365` reconstructs the full matrix without deduplicating periodic images.
- `fixture_tools/fixture-v1/reference/source-reference.npz` and the retained `additional_frames_v1` reference bundles already contain original-H64 KKT and auxiliary solutions. No new solve is needed. Rebind them through the existing canonical fixture/cohort audits.

## Analytic quantity and required checks

For each retained half-edge, let `a=(gamma_i*gamma_j)^(-3/2)`, `u=r^3+a`, and `T(r)=sum(t_k*r^k)`. The exported coefficient is

`h(r)=14.4*T(r)*u^(-1/3)` and

`h'(r)=14.4*[T'(r)*u^(-1/3)-T(r)*r^2*u^(-4/3)]`.

For displacement `d=x_j-x_i`, add `q_i*q_j*h'(r)*d/r` to atom i and its negative to j. This is `-partial E_QEq/partial x` **at fixed q**, in eV/angstrom. Constant type chi/eta contribute no position derivative. Each source half-edge is used once, preserving multiplicities; self-image endpoint contributions cancel at fixed cell. Do not silently deduplicate edges or substitute a nearest-image graph.

Before evaluating endpoints: independently recompute every edge coefficient from the recorded gamma/cutoff/displacement, compare to exported FP64 values with a documented FP64 rounding allowance, and reconstruct every H64 coefficient. Check displacement orientation against position/cell images; verify all selected frames are safely separated from cutoff and image-switch boundaries. The current 25-angstrom orthogonal box and 10-angstrom cutoff simplify this, but the code must verify it rather than rely on a comment.

Tiny tests should check analytic pair derivatives against central differences at several step sizes; two-atom force sign/action–reaction; a three-atom cancellation case; periodic-image translation invariance; half-edge multiplicity; and constant chi/eta derivatives. A fixed-charge finite difference must hold q and image labels constant. A derivative test that re-solves charges would test a different quantity.

## Proposed bounded saved-only experiment

Freeze six endpoints before evaluation: native ABI5 and ABI6 frame0; centered host frame0 from `centering_screen_v1`; and all three `centered_cohort_v1` endpoints at frames1,7,15. Bind native raw capture/receipt/final-audit joins and host endpoint/canonical-audit hashes. Read q directly; no cleanup projection, best-iterate selection, new tolerance, or solver trajectory.

For each, evaluate source-H64 reference and candidate energy and frozen-charge force, reporting energy error in eV and eV/atom plus force-component RMSE, maximum component and maximum per-atom vector error in eV/angstrom. Also retain absolute projected gradient in eV/e, relative gradient, charge error and neutrality. Include the represented-H32 reference in each frame to distinguish coefficient-quantization error from the solver's saved error. Report both signed and absolute differences; use absolute force errors because relative errors are unstable near zero force.

Avoid cancellation and neutrality confusion in energy reporting. For source reference `q*`, `e=q-q*`, and `Hq*+chi+lambda*1=0`,

`E(q)-E(q*) = 0.5*e^T H e - lambda*sum(e)`.

Report the quadratic term and the neutrality term separately, checking this identity against the direct objective. Do not present the raw objective difference as a nonnegative variational gap when q has a nonzero charge defect, or silently alter q to remove that defect.

One <=120-second host operation should be ample for six saved vectors and four 105-atom systems, but this is an estimate, not a measured runtime. No factorization, trajectory, parameter tuning or native invocation is required. These results would quantify observable sensitivity of our fixed surrogate. Only an explicit subsequent application-level error budget could tell us whether a faster, less accurate numerical policy is useful; this study alone cannot retroactively requalify any failed strict result.
