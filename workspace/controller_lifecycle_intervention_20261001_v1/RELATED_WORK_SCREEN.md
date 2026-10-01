# Publication boundary for endpoint correction

The lifecycle intervention is an engineering and measurement check, not a
solver novelty claim. A separate possible contribution around FP32 endpoint
acceptance must survive simple existing conservation controls before another
large performance campaign is justified. This is a bounded adjacent-literature
screen, not an exhaustive novelty review or a complete reading of every paper.

## Primary sources and their limits

Rump, Ogita and Oishi present faithful floating-point summation, including exact
return when the exact sum is representable. This makes accurate summation an
existing numerical primitive, not a novelty supplied by this project. The
publisher abstract was reviewed; it does not establish an endpoint-repair
algorithm for our fixed FP32 QEq gates.
[SIAM paper](https://epubs.siam.org/doi/abs/10.1137/050645671).

A 2026 Computer Physics Communications paper describes projection onto linear
conservation constraints and reports machine-level accuracy. Its publisher
abstract was available through search; attempts to open the full article and
DOI returned access errors. The abstract is enough to reject a broad claim that
post-correction or conservation projection itself is new, but not enough to
decide whether our adjacent-FP32 prefix rule has been published before.
[Publisher record](https://www.sciencedirect.com/science/article/pii/S001046552600055X).

LAMMPS documents a total-zero constraint for qeq/reaxff. In a different model,
electrode/conq with symmetry enabled, it fixes the last electrode group charge
from the negative sum of the others. The latter is an adjacent scalar
compensation idea, not proof that one atom's FP32 correction passes our residual,
charge-error and two neutrality evaluations.
[QEq documentation](https://docs.lammps.org/fix_qeq_reaxff.html),
[electrode documentation](https://docs.lammps.org/fix_electrode.html).

## Smallest useful next falsification gate

Before treating the qualified prefix correction as a candidate paper result,
compare it on saved uncorrected endpoints with prescribed, fully paid simple
controls: higher-precision mean removal and scalar charge compensation at fixed
or magnitude-selected coordinates. These would be our explicit implementations
of common ideas, not claimed reproductions of the cited plasma method.

Keep the exact represented problem, original online reduction, residual gate,
independent charge-error check, all failures and all correction costs. Do not
replace the original acceptance gate with a more permissive sum. This should be
a new frozen checkpoint-only experiment, not a retimed solver or a new chemistry
solve, and should run only after the current timing campaign is terminal.

If a simple control matches or improves coverage, ordinary correction remains
the parsimonious explanation and the prefix rule needs a stronger justification.
If controls fail, that is still not novelty proof: a mechanism, bounded
perturbation argument, broader prospective validation and prior-art distinction
would remain necessary. Publication readiness is not established either way.
