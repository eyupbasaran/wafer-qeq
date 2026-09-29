# A2 objective transduction protocol v1 freeze candidate

Status: **not externally activated; no simulator or held-out A2 run is
authorized**

The authoritative structured candidate is
`a2-objective-transduction-protocol-v1-freeze-candidate.json`. It exists to
prevent an abstract scheduling result from becoming the paper's central claim
unless its direction survives one generic CSL implementation and complete
Fabric Simulator cycle measurement.

## Separation from tuning and held-out evidence

The sampling unit is a whole parent chemistry system or adversarial generator
group. The transduction-audit partition is disjoint from development,
hyperparameter tuning, validation control selection, and held-out A2. The
globally coherent primary control and full A2 configuration are frozen on
earlier partitions before any transduction-audit outcome is opened.

No Fabric Simulator work under this protocol may start until the immutable
baseline, partition, methods, backend, compiler image, measurement code,
analysis code, environment, independent review, and external activation
receipt are content-addressed. A failed audit partition is spent; changing the
objective requires a prospective amendment and a new untouched audit
partition.

## Exact question

For every audit case, independently verified A2 and primary-control schedules
are lowered through the same compiled generic interpreter. Layout, PE source,
image, resource reservations, runtime entrypoint, and measurement boundary are
byte-identical. Only verified descriptor/program and arena inputs may differ.

The primary cycle endpoint starts after resident inputs and descriptors are
present and ends after the final all-PE stage barrier and terminal status
transition. Compilation, preprocessing, upload, readback, host verification,
and evidence serialization are excluded from this narrow endpoint but
reported separately. Each arm/case receives three cold-reset repetitions;
cycles, outputs, status, and trace must be byte-identical across all three.

## Gates

The exact integer sign of the A2-minus-control epoch difference must agree
with the sign of the A2-minus-control cycle difference. Ties are retained, not
dropped. Case indicators are averaged inside each whole group and then with
equal group weight inside each family. Both chemistry-derived and adversarial
families must achieve:

- point concordance at least `0.80`;
- whole-group bootstrap lower 95 percent endpoint at least `0.60`; and
- a complete-cycle geometric-mean A2/control ratio strictly below `1`.

The bootstrap uses 100,000 deterministic SHA-256 whole-group replicates.
Both families require at least eight independent groups and complete paired
coverage. Any compile, audit, simulator, repeatability, verification, output,
status, trace, or positive-cycle failure kills transduction without
imputation.

If any gate fails, held-out A2 stays closed. The project either narrows to an
abstract CMPS result or defines a device-aware objective using already-spent
development/validation evidence and evaluates it on a new untouched
transduction partition.

Passing this gate would justify opening held-out A2 only. It would not itself
be a held-out algorithm result, end-to-end QEq speedup, physical WSE-3 result,
or surrogate theorem.
