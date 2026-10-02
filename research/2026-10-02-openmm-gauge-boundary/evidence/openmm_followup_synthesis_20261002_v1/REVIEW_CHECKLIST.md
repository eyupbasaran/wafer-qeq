# What this finding can support, and what could still defeat a paper

The best-supported direction is a **software-verification case study of
constant-potential stopping contracts**, not a Cerebras performance paper or
a new conjugate-gradient algorithm. The original QEq/FP32 results and their
negative application-need decision remain historical evidence, not evidence
for this new contract.

## Claims with a direct test

| Claim | Evidence | Boundary |
|---|---|---|
| A maintained interface's charge tolerance can be violated | Official 8.6.1 calls, exact zero/pair witnesses, full native PME readback | Reference, one host |
| A normalized-preconditioner exit has a size-dependent failure region | Pinned source algebra; previous scaling cohort; prospective 18432/20000 boundary at three process repetitions | Standard mathematics, ideal symmetric mode |
| Tiny static response can be suppressed or distorted | Warm nonzero-bias sequences; unchanged default tolerance | Microvolt probe, small absolute charge error, no chemical observable |
| Disabling preconditioning is not a general remedy | Both bias signs fail with a common 10 V target shift in official CG | This four-corner fixture, not a universal failure rate |
| Common-mode contamination is a plausible causal path | Source-order replay, exact numerator decomposition, isolated projected-alpha counterfactual | Three of four replay matches qualify; positive-shifted comparison remains unqualified |
| Removing the secondary successful exit affects the targeted original failures | Native one-file causal repair and matched controls; 68 selected upstream static calls | Not whole-suite, all-platform or MD qualification |
| A reviewer can reproduce a small contradiction without the large source archive | Small warm-pair public-API artifact and earlier cold-zero artifact | Same-host local qualification, not external reproduction |

## Objections the manuscript must answer honestly

1. **Is this only a bug report?** Possibly. The prospective size prediction,
   exact oracle-free witnesses and causal diagnosis add explanatory value,
   but enough novelty for a full research paper has not been established.
   A software/numerical-verification contribution is a hypothesis for review,
   not an admission that packaging itself is research.
2. **Does it matter in a production platform?** Not demonstrated. Reference is
   a documented validation baseline, but CPU/Common have material differences.
   Optimized CPU was blocked before a Context; no GPU or MD was run.
3. **Are the response errors physically important?** Not yet demonstrated.
   Relative finite-difference error is large while absolute charge error is
   small. Do not infer electrolyte capacitance, energy drift or chemistry.
4. **Does the API promise an exact electrostatic solution?** The stated RMS
   potential tolerance and the solver's main projected-gradient gate are the
   contract under examination. The separate PME approximation is not silently
   equated to exact electrostatics. Exact same-vector witnesses avoid that
   operator discrepancy; native readback evaluates the actual PME operator.
5. **Was a threshold chosen after seeing failures?** The default `1e-4` remains
   unchanged. New size predictions and controls were registered before those
   sizes ran. The replay gate miss is retained, not retuned away.
6. **Was the causal patch a safe production fix?** No such claim. Upstream
   retained the secondary branch for rare breakdown prevention. A real patch
   needs a residual-qualified return and an explicit safe failure/restart path,
   followed by maintained-platform regression testing.
7. **Are repeated counts independent evidence?** No. Repeated points, paired
   witnesses, exposed corners and process repeats are identified separately.
   Native response counts exclude replay and artifact-qualification calls.
8. **Is the current upstream version already different?** The latest-release
   and default-branch source check is preserved. The solver body matches the
   tested pin; the current default-branch binary was not executed.
9. **Were negative or blocked studies hidden?** No. The water-response test
   completed zero of 288 planned endpoints after an application-control block.
   A malformed native readback and both the failed and successful recovery
   analyses remain in the complete evidence archive.
10. **Has anyone independent confirmed it?** Not yet. There has been no external
    reproduction, maintainer response, public issue/PR or peer review.

## Highest-value next evidence, not current authorization

First obtain an independent execution of the small public-API witness and a
maintainer review of the precise contract/branch. Then qualify a safe repair
on an authorized maintained production platform with all relevant static and
dynamic tests. Only after that select a predeclared application-level observable
and realistic workload. A water or MD extension must not route around the
current application-control block, and no VM window or spending is renewed by
this checklist. A venue decision should follow the novelty and utility review,
not a deadline-driven claim that a paper is already publishable.
