# Experiment 014: A1.2 diagnostic work counters

This tranche instruments the unchanged A1.1 scheduler and matching primitive.
It counts deterministic packing-DP transitions, SSAP control-flow work, and
frontier collection sizes. Every measured result is replayed against an
uninstrumented result, and the probe fails if scheduling semantics differ.

This is diagnosis only. It implements no scheduler remediation and is not the
frozen preregistered scaling run. The machine-readable output sets
`frozen_preregistration_conformance` to `false` because:

- its synthetic size matrix differs from the frozen protocol;
- the required 17-counter aggregate and structural-peak matrix are absent;
- the frozen M4 case and full hash-seed matrix are absent;
- no A1.2 scheduler remediation is implemented.

The present diagnostic families expose quadratic work: same-link packing
transitions and chain remaining-set sort inputs grow exactly 4x per input
doubling, while directed-grid SSAP edge scans grow about 4x as candidate count
roughly doubles. Accordingly, the probe also sets
`scheduler_scalability_label_allowed` to `false`.

Run the small CI probe:

```bash
python experiments/014_scaling_a12/run_probe.py --quick
```

Run the larger diagnostic matrix:

```bash
python experiments/014_scaling_a12/run_probe.py
```

Neither command records host time, Fabric Simulator execution, or physical
WSE performance.
