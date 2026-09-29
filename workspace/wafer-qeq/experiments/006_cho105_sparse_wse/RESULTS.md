# M0 results: exact CHO105 sparse dual SpMV

## Outcome

M0 compiled for WSE-3 and passed two separate deterministic SDK 2.10.0 Fabric Simulator
executions on 2026-07-19. The 15 x 7 program rectangle mapped one atom and one
sparse Hessian row to each of 105 PEs. In both executions, every PE received the
same two global vectors, both device sparse products matched the ordered host
float32 oracle exactly, and the global checksum was
`[-635.89501953125, 105.0]`.

The canonical emitted record is [M0_RESULT.json](M0_RESULT.json). Both runs
reported:

| Quantity | Result |
|---|---:|
| Explicitly timestamped kernel region | 9,864 simulated PE cycles |
| Maximum device-versus-host SpMV error | 0.0 |
| Maximum host f32 final-vector residual | 1.9073486328125e-06 |
| Frame-0 off-diagonal entries | 2,067 |
| Fixed-union / intersection entries | 2,074 / 2,061 |
| Maximum union degree | 66 |

`simulator_cycles` is computed from synchronized per-PE timestamps surrounding
one packed dual-vector allreduce, the fused row product, and the two-scalar
checksum allreduce. It is not wall-clock time and is not a hardware latency
measurement.

## Exact payload and build

- Dataset: `lammps-reaxff-cho105-exact-v1`, source timestep 0.
- Chemistry payload SHA-256:
  `1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83`.
- Source-evidence SHA-256:
  `9f11bf576310804b3456802f37249a2e504bcb299e47447d96686a48f0d6df74`.
- Dataset manifest SHA-256:
  `2e39c85718e8e5ce04aca92c3b80147a6d16f76b3bf7956e844ec5b93605d42b`.
- Target: `--arch=wse3`; fabric `22 x 9`; program rectangle `15 x 7` at
  offset `(4,1)`.
- Compiler/runtime container:
  `sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif`.
- Compile parameters: `N=105`, `MAX_DEGREE=66`, `REDUCE_COLOR_ID=8`.
- Compiled `out.json` SHA-256:
  `a3832e5a414a2c15a3f8373c9383d3a5b83d84877d2feba321f7e1c469f4bb66`.
- Generated memcpy-routes ELF SHA-256:
  `8024512e9f6709a390df9cbf18c02f42128da3adad44dcbd67e8f45219d8d807`.

The compiled source hashes were:

| File | SHA-256 |
|---|---|
| `layout.csl` | `4f767c8ecf932c02ace1996c78265c22fef473488ec9156f85773d562886a471` |
| `pe.csl` | `63e2d88d59ee81d1aacbcfd2365edd4deae862564779477de19fd3159a2a82f1` |
| `preprocess.py` | `88c9d4178134f383194f70e7e80e939ba6d100bed5ae808507924f45eb6431f0` |
| `run.py` | `6aebd4fa7484ae3f330c16aed5ac9169b3f7d710c722626fd5395b22e3c8ac6e` |

The host was x86-64 Ubuntu 24.04 with Linux
`6.17.0-1019-aws`. The official SDK allreduce sources are retained unmodified
under `third_party/cerebras_allreduce` with their Apache-2.0 license and
source hashes.

## Replication audit

Raw simulator artifacts are retained in the ignored local `results/m0-run-a`
and `results/m0-run-b` directories. Their hashes are:

| Artifact | Run A | Run B |
|---|---|---|
| `RESULT_JSON.json` | `c9c98ae15214be19b3b89926b4cce32bed9bf9c5232e470c394f04a503c6907d` | same |
| `simconfig.json` | `ac8861b1a0ab97042fb33484d83a4d3ef124877e9bef550a89a5efe1f6da2be3` | same |
| `sim.log` | `38a65a1e92dfa1a34129a1e2fa8bfd5bdfee3952d4941b836c1e1e73d18956c3` | `100c2d0eb0cf9e13be43a31b0c72102be9200ee971f9e8de7daa020edbbeb05d` |
| `sim_stats.json` | `2faab756610ca96a82c645db7e196e2e4a21b4f4d16f291af55b7b95fcaee67a` | `ab13cab3a763dd73337a6aba322c18f6fd245f542a9d58d9f5efefaa07b3e9f7` |

The logs are not byte-identical because the simulator generated a fresh
invocation key and recorded different host wall times. Full-simulation idle
shutdown occurred at cycle 162,070 in Run A and 162,066 in Run B. These four
post-kernel cycles are outside the timestamped region. Both logs report exactly
1,428,666 wavelets, 2,879,400 instruction dispatches, and 11,942,254 pipelined
instructions; the canonical scientific result and the 9,864-cycle measured
region are identical.

## Claim boundary

This is a correctness and mapping result for a communication-heavy baseline.
Each PE contributes two values to a zero-filled 210-element vector, and an
allreduce replicates that entire vector on every PE before the local sparse
row product. The result demonstrates that the exact LAMMPS-derived 105-atom
operator can be mapped and replayed across 105 WSE-3-targeted PEs with exact
host/device f32 agreement.

This M0 result does **not by itself** demonstrate a distributed QEq solve, a
scalable neighbor exchange, a 16-frame device replay, WSE-3 hardware
performance, wall-clock latency, throughput, energy efficiency, or superiority
to CPU/GPU software.  The later M1 and M2 records add the two-RHS PCG and
trajectory correctness gates; they do not change this M0-specific boundary or
establish physical-hardware performance.
