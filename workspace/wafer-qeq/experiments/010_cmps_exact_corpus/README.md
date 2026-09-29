# Experiment 010: portable K1 CMPS exact differential corpus v2

This package freezes 65 deterministic tiny cases for the abstract CMPS
compiler problem: multicast topology, packing, causal epochs, slots, named
send/receive resources, aggregate fanout, and persistent resident memory.

The v2 corpus preserves the v1 numerical outcomes:

- 50 exhaustive optimal cases with exact oracle/fixed-tree-MILP epoch
  agreement;
- 11 completed exhaustive infeasibility cases;
- 4 intentional search-cap cases that claim neither optimality nor
  infeasibility; and
- zero differential mismatches.

For every feasible case the default replay independently verifies the oracle
schedule, solves the oracle trees with the fixed-tree time-expanded MILP,
requires exact epoch agreement, replays every current epoch lower bound,
checks the MILP zero-gap and exact integer-row witness, and rebuilds both
fixed-batch precedence certificates. Lower-bound records now hash-bind the
exact workload, abstract profile, fixed-tree set, and replayed schedule.

## Canonical portability

Canonical case, summary, content, and manifest equality does **not** include
the host OS, machine, Python implementation/version/build/compiler, or other
exact runtime identity. Those fields are emitted only as a noncanonical
`runtime_diagnostic` in runner output. Repository-relative implementation
source paths and their SHA-256 digests remain canonical and source drift fails
closed.

Numerical certificate provenance is intentionally not weakened: SciPy/HiGHS
solver names, versions, zero-gap fields, and replay details remain inside each
MILP certificate. A solver/certificate change therefore requires a new seal.

## Controlled use

Intentionally regenerate all canonical files:

```text
python experiments/010_cmps_exact_corpus/run_corpus.py --write
```

Default independent byte replay, including oracle and MILP reruns:

```text
python experiments/010_cmps_exact_corpus/run_corpus.py
```

Canonical source/content integrity only:

```text
python experiments/010_cmps_exact_corpus/run_corpus.py --integrity-only
```

## Version and supersession

Version 2 explicitly supersedes the frozen v1 evidence:

- manifest file SHA-256:
  `028839bfec0fc9968a8d679fd46e6e98c21439514c9afb5b6604f9b55078103d`
- content SHA-256:
  `8cd4db24886ef8a40463013d2ac61a621ec80409d08ea05a36b48139e9a66a88`
- case-record-set SHA-256:
  `0419f1c2af0fabc1bbad195b294ae49267e9541658727bd277b26b229af3781b`
- summary file SHA-256:
  `0763af78f586e47466f768a2e8d1c39bfaa73ab090e49ee5c799ab4d656dbc3f`

The controlled v2 seal digests are populated after `--write` and replay:

- manifest file SHA-256:
  `74cb9795ceb3d80327b5176780dfef69e9ba25f6e07540095cb5b6ab87a846c1`
- content SHA-256:
  `115a16b0711b1212f78c21fd287fcf864c7baa97deaf9aba88c31c095ff8af3d`
- case-record-set SHA-256:
  `9306710f435025939d9061094a34f6b1d5069b655845c3a83f5813d7ff6be9f1`
- summary file SHA-256:
  `077c3f9b4583ff203913a2f645e79c5ff8f9e2a5d300dec6d0499ca135c810c1`

## Exact claim boundary

The evidence applies only to the 65 enumerated cases under the version-1
abstract fixed-placement route/pack/slot/epoch model. The exhaustive oracle
proves optimality or infeasibility only where it completes. The fixed-tree
SciPy/HiGHS result is a numerical zero-gap certificate paired with exact
integer-row and independent verifier replay, not a formal solver proof.

The corpus makes no claim of cross-case generalization, variable-tree global
optimality beyond the exhaustive oracle cases, CSL image legality, Fabric
Simulator execution, physical cycles, or WSE performance.
