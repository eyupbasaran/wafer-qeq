# Primary literature boundaries for the QEq claims

This limited review checks the nearest identified work for the claims under
consideration. It cannot establish that no other relevant paper exists. A
failure to find an exact wafer-scale QEq title is not evidence of priority.
The statements below are deliberately narrower than a full-method comparison.

## QEq preconditioning and total cost

O'Hearn, Alperen and Aktulga's *Fast Solvers for Charge Distribution Models on
Shared Memory Platforms* explicitly considers combined preconditioner
construction and solver time, including SAI and incomplete-factor methods
against Jacobi. Thus, reducing QEq iterations using an approximate inverse,
or charging construction as well as solve time, is not our novelty.
[Publisher abstract, SISC 42, C1–C22, 2020](https://epubs.siam.org/doi/10.1137/18M1224684).

Access scope: publisher abstract, metadata and references. The publisher PDF
link redirected to the abstract/access page. No detailed equivalence claim is
made about factor construction, reuse policy, numerical gates or implementation
in that paper. In particular, we have not rerun PuReMD as a matched control.

## Architecture aware factor patterns

Laut, Casas and Borrell's FSAIE-Comm considers extending factor patterns without
increasing distributed communication. Laut, Borrell and Casas's GFSAI considers
GPU locality and coalescing alongside numerical quality. These precedents
exclude a generic claim that making FSAI architecture aware is new.
[FSAIE-Comm institutional record, HPDC 2022](https://upcommons.upc.edu/entities/publication/1c8a7882-038e-4bb3-8a12-d90e9bb2ec37),
[GFSAI author manuscript, HPDC 2024](https://upcommons.upc.edu/bitstream/2117/419540/1/GFSAI___HPDC24___Camera_Ready.pdf).

Access scope: search-indexed text from those primary institutional records,
including the GFSAI first page; direct retrieval of the record/manuscripts
failed in this review. The full methods were not compared. Neither paper's
reported performance is a baseline measurement for our matrices or machine.
No conclusion that our frozen factor rule duplicates all of either method is
admitted. A future method claim would require full-text comparison and the
strongest applicable implementations under equal resource and accuracy limits.

## WSE communication and code memory

*Near-Optimal Wafer-Scale Reduce* models depth, distance, contention and total
communication distance, then uses the model to choose communication algorithms.
It already supplies a model-driven alternative to judging communication by
payload alone. [Luczynski et al., 2024, sections 3 and 8](https://arxiv.org/html/2404.15888v1).

*Unstructured Hydrodynamics on Spatial Dataflow Architectures* jointly treats
code and data decomposition. Its sections III–VI explicitly account for local
instructions, data, communication and limited per-PE storage. It compares ways
to handle a program that does not fit, including a control system and
subprogram placement. [Luczynski et al., 2026 preprint](https://arxiv.org/html/2607.18650v1).

Access scope: primary HTML methods and evaluation passages. Our inference is
that a memory-link failure, shared-controller design, or generic communication
cost model is not by itself a new systems contribution. The failures of our
specific images do not prove that FSAI or a full SDK-controlled QEq solve can
never fit. These sources also do not provide the missing matched QEq solve.

## Verification and correction are established theory

Rump's survey gives inverse-defect verification and floating-point error
bounds. Minamihata et al. discuss residual error bounds with a correction
vector, including the established staggered-correction construction. Our
represented-system certificates instantiate these ideas; no new general
verification theorem is claimed.
[Rump, Verification methods, 2010, theorem 1.1 and section 2](https://www.tuhh.de/ti3/rump/intlab/ActaNumerica2010.pdf),
[Minamihata et al., 2013, theorem 4.2 and equations 6–7](https://www.reliable-computing.org/reliable-computing-19-pp-127-141.pdf).

Access scope: primary PDF theorem passages. Our exact arithmetic and byte
custody checks remain implementation evidence under their documented machine
arithmetic assumptions. They do not remove factor/inverse setup costs,
establish original mathematics, or certify the physical model.

## Charge accuracy is not a full molecular dynamics validation

Kocer et al.'s iQEq study assesses charges, forces, scaling and a molecular
dynamics trajectory. Its charge model and implementation differ from ours;
its accuracy thresholds are not substituted for our frozen gates. It illustrates
that a chemistry-oriented performance claim has obligations beyond accepting
a represented linear system.
[Iterative charge equilibration for fourth-generation high-dimensional neural network potentials, JCP 2025, sections III.2–III.3](https://arxiv.org/html/2502.07907v2).

Access scope: primary HTML methods, accuracy and trajectory passages. We do
not claim an error in this external work or transfer its empirical accuracy
to ours. Our algebraically constructed stress vectors are not failures of its
solver or of our preserved native trajectories.

## Interpretation

These sources establish prior-art boundaries, not proof that every specialized
QEq/WSE research question is exhausted. The unresolved opportunity would be a
specific mechanism whose prediction survives strong matched controls and
unexposed systems. The current archive has not supplied that validation. More
citations or a polished manuscript cannot substitute for it.
