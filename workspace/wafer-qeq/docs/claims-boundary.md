# Claims boundary

## Claims supported by Fabric Simulator

- CSL compilation and functional correctness.
- Numerical error and convergence.
- Conservation of total charge.
- PE mapping and local-memory feasibility.
- Route, task, wavelet, and backpressure behavior.
- Simulator cycle counts.
- Relative simulator-cycle comparisons between controlled kernel variants.

Preferred language:

> Validated on the WSE-3 Fabric Simulator for correctness, mapping,
> communication behavior, memory feasibility, and simulator-cycle cost.

## Claims not supported by Fabric Simulator

- Measured WSE-3 runtime or throughput.
- Speedup over CPU or GPU hardware.
- Full-wafer scaling.
- Power or energy efficiency.
- Production time to solution.

Simulator wall time is workstation/container execution time and must not be
reported as WSE runtime.

## Novelty boundary

Public searches are evidence, not proof of novelty. Before a paper or patent:

1. refresh arXiv, conference, journal, and patent searches;
2. check Cerebras, Sandia, and WSE MD author disclosures;
3. distinguish generic PCG and generic QEq prior art from the proposed fused,
   trajectory-coherent, topology-aware contribution;
4. document the exact search date and search terms.

