# OpenMM stopping branch history and repair scope

The current stopping-contract counterexample is a credible implementation finding, but the causal patch is not yet a production fix. Upstream discussion shows that the secondary convergence branch was deliberately retained to avoid rare numerical failures. That history makes regression and breakdown handling necessary, not optional. This review is for the project owner and external research reviewers; it does not claim that a new general conjugate-gradient method has been discovered.

## What upstream discussion establishes

Constant-potential support entered OpenMM through [PR 4870](https://github.com/openmm/openmm/pull/4870), merged on 12 September 2025 as `f55abcaa5f70fbafe25f290a008c7482e3dfce1a`. The review covers Reference, optimized CPU and GPU implementations. It is a feature introduction, not an independent assessment of our present counterexample.

In a [10 July 2025 review exchange](https://github.com/openmm/openmm/pull/4870#issuecomment-3058719091), the reviewer asked whether one of two convergence checks could be removed to reduce transfers. The [author's reply](https://github.com/openmm/openmm/pull/4870#issuecomment-3058939014) explains that both checks prevented rare failures and NaN charges, with single precision more susceptible. Therefore simply deleting the small-step test is not a justified cross-platform production recommendation. Our Reference-only causal intervention also rejects nonpositive or nonfinite step curvature; its finite regression coverage does not recover all of that original safety evidence.

An [earlier draft discussion](https://github.com/openmm/openmm/pull/4870#discussion_r2040657782) describes a charge-step tolerance. That was an intermediate design. The current API and pinned code use projected potential-gradient RMS for the main convergence test. We must not mix the draft units with the present contract.

The retrieved history for `ReferenceConstantPotential.cpp` contains the feature merge, a header-maintenance change, and the [Reference PME refactor](https://github.com/openmm/openmm/commit/74912095a9b4c8ac7d8e8be41d48bc069b1c21a0). A separate historical draft change discussed constrained-CG numerical stability, but this review does not establish the exact first commit introducing the current small-Ap successful exit.

[PR 5109](https://github.com/openmm/openmm/pull/5109) fixes a GPU neighbor-list resizing problem that could produce incorrect charges. It is a different mechanism and neither validates nor refutes the stopping-contract finding.

## Platform boundaries

The pinned version is OpenMM 8.6.1, source commit `b399af4725573963b46d6c1083fdcf7a37615857`. Runtime results in this project concern **Reference**. The official optimized CPU plugin was blocked by Windows Application Control with error 4551 before creating a CPU Context. No bypass was attempted. CUDA, HIP and OpenCL were not executed.

Source inspection finds an analogous small-Ap acceptance branch in the optimized CPU and Common implementations. It also finds relevant differences: CPU/Common disable the preconditioner when the diagonal coefficients are equal, while Reference honors the requested flag; CPU uses an extrapolated charge history rather than Reference's retained charges. These are hypotheses for separate platform tests, not measured CPU/GPU failures. In particular, the equal-width Reference witness cannot simply be relabeled as a GPU witness.

OpenMM documents Reference as a clear implementation baseline, generally too slow for production, and [uses it for cross-platform validation](https://docs.openmm.org/latest/userguide/library/07_testing_validation.html). A Reference defect matters for that role, but is not by itself evidence of errors in published production trajectories. See also the [platform descriptions](https://docs.openmm.org/latest/userguide/library/01_introduction.html#platforms).

## Novelty and publication limits

Constrained conjugate-gradient methods, residual-based stopping, sensitivity to preconditioner scaling and metamorphic testing are established ideas. The historical implementation itself cites [Shariff 1995](https://doi.org/10.1016/0898-1221(95)00161-Q). We inspected that paper's abstract and bibliographic record, not its full argument. The general method must not be sold as new.

The narrower candidate contribution is a reproducible current-library counterexample with a source-level mechanism, a predicted size-dependent failure region, oracle-free exact charge-pair contradictions, and a causal Reference repair with explicit safety limits. The observed numerical errors are small in absolute charge, and the finite-response probes use microvolt-scale target increments. No downstream MD or chemical observable error has been demonstrated.

The saved GitHub searches returned 33 matches for the quoted constant-potential phrase, zero for the single-token name, and one unrelated preconditioner/convergence match. Targeted PR metadata and the first-page comment counts were also retrieved. These queries are **not an exhaustive novelty search**. Absence of an obvious matching issue is not proof of priority. No public issue, pull request or maintainer message has been posted by this project.

## Preserved review evidence

`SEARCH_RECEIPT.json` and `DETAILS_RECEIPT.json` identify the exact read-only API queries, retrieval times, response sizes and SHA256 values. Raw API responses, command records and stderr files are retained alongside this note. They distinguish primary-source facts from our interpretation and allow a reviewer to check the dates, wording and scope.
