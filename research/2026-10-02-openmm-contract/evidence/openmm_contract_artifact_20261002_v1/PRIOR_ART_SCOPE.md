# Prior work and the proposed contribution boundary

This is a targeted novelty check, not a systematic literature review or a
claim that no equivalent result exists. The proposed contribution is a
specific software-verification case study. It is not a new preconditioner,
physical electrode model, residual norm, exact-arithmetic method, or
metamorphic-testing principle.

## Existing upstream tests

The pinned [OpenMM test header](https://github.com/openmm/openmm/blob/b399af4725573963b46d6c1083fdcf7a37615857/tests/TestConstantPotentialForce.h)
was inspected directly from the preserved source tree. It already includes
small constrained systems, charge constraints, parameter updates checked
against a fresh Context, comparisons among charge solvers, and two
parallel-plate-capacitor tests. The inspected capacitor functions each use
768 electrode particles, potential100 followed by-200 kJ/mol/e, and a
continuum-capacitance comparison tolerance of1e-3. These are facts about
those two functions, not a claim about every test in the repository.

The [Reference test file](https://github.com/openmm/openmm/blob/b399af4725573963b46d6c1083fdcf7a37615857/platforms/reference/tests/TestReferenceConstantPotentialForce.cpp)
also contains a force/energy finite-difference test and calls an energy
conservation test. These source files were read; the upstream test suite
and its MD steps were **not executed** in this static-only study.

Consequently, claiming to introduce parallel-plate, warm/fresh Context or
finite-difference verification would be incorrect. The narrower addition
is systematic exposure of the secondary `A*p` convergence exit using
known-residual targets and replication/parameter scales that interact
with normalized preconditioning. The unmodified implementation passes
our ordinary-scale controls yet fails the separately constructed exact
counterexamples. A portable regression should complement existing tests,
not suggest they never existed.

## Physical and numerical literature

| Primary source and reviewed scope | What is already established | What remains specific to this study |
|---|---|---|
| [Scalfi et al., PCCP2020](https://arxiv.org/abs/1911.09351), abstract and bibliographic record | Electroneutrality, charge fluctuations and empty-capacitor contributions to differential capacitance | This work diagnoses an implementation exit; it does not derive a new thermodynamic capacitance formula |
| [Huang et al., JCTC2023](https://doi.org/10.1021/acs.jctc.3c00226), primary repository abstract; full article not inspected here | Convergence metrics, history-based predictions and energy conservation in induced-dipole calculations | The precise current OpenMM `A*p` false-success branch and native repair; not a first claim that inaccurate iterative solves can have history effects |
| [Netlib Templates](https://netlib.org/templates/templates.html), stopping-criterion discussion consulted earlier in this study | Residual and preconditioned norm distinctions | The source-normalized1/N scaling and its tested false-success consequences in this implementation |
| [Lin, Simon and Niu](https://pmc.ncbi.nlm.nih.gov/articles/PMC7252536/), scientific-software metamorphic-testing work consulted earlier | Domain relations and metamorphic testing for scientific codes | The concrete charge-solver counterexamples, quantitative failure conditions and causal interventions |
| [OpenMM API](https://docs.openmm.org/latest/api-c%2B%2B/generated/ConstantPotentialForce.html) and pinned header | RMS electrode-potential tolerance as the solver's public contract | Direct evidence that one success exit can violate that contract |

Access limitations matter: the RSC and ScienceDirect full pages could not
be retrieved in this follow-up. No unseen article details are used as
evidence. Search results are leads, not proof of a unique contribution.
The narrow documentation and source observations above do not establish
historical priority for this defect.

## What a defensible paper would need to claim

A focused manuscript can present an exact black-box counterexample, the
mechanism and size-scaling prediction, the successful and negative native
controls, a frozen causal patch, and a portable test. The related legacy
CONP stopping and force-assembly findings can provide context, but should
not be combined into an unsupported claim that all constant-potential
engines share the same defect.

The unresolved publication questions are whether the specific diagnosis
has already been reported, whether an independent environment reproduces
it, and whether the resulting verification lesson is sufficiently useful
for a software or computational-methods audience. Realistic trajectory
impact, electrolyte capacitance changes and general performance benefits
have not been demonstrated. An issue-quality result can be valuable
without automatically being a paper-quality contribution.
