# Experiment 017 rectilinear development receipt

Date: 2026-07-27

Status: synthetic development-source evidence only; not confirmatory and not
evidence-eligible.

`rectilinear-production-full-receipt.json` is the primary canonical output of:

```text
python tools/run_experiment017_rectilinear_production_probe.py --full
```

The receipt audits candidate construction on all 112 registered parents and
replays 144 optimizer cells over the 36-parent core. Its
representation-invariant source checks pass, while canonical endpoint ties
remain explicit diagnostics. The smaller
`rectilinear-production-core-receipt.json` binds the same optimizer core with
candidate construction restricted to those 36 parents.

`mirrored-overlap-annihilation-all112-receipt.json` is a separate,
development-only output of:

```text
python tools/probe_experiment017_mirrored_sham.py --all-registered
```

It audits 112 secondary sham parents and 448 optimizer cells. All 224
capacity-`2p` observations retain registered `II` in both arms, and both arms
have equal scientific endpoints in all 224 capacity-`p` observations. The
receipt explicitly labels this construction a **secondary unmatched structural
overlap-annihilation control** with overlap signature `(a, 0, 0, 0)`. It is not
eligible as the primary matched sham.

`rectilinear-primary-sham-geometry-search-receipt.json` is an outcome-free
search over every monotone shortest alternative at the fixed main-family
endpoints. It establishes that the stronger `(a, 0, 0, a)` overlap signature
is geometrically feasible exactly when `c >= 2`: 70/112 registered parents and
24/36 core parents. All 42 `c = 1` parents are infeasible under the frozen
endpoint and direction nuisances. Same-mesh relocation finds 41 structurally
feasible `c = 1` cases only by changing role-1 direction counts; the smallest
3x3 case remains infeasible. Those relocations are not selected as genuine
matched shams. Its internal receipt-field SHA-256 is:

```text
4aa7159190674713a36f0ba1783a384d437d3de403e32a5fa24303ab6c587032
```

All receipts deny runtime equivalence, Fabric Simulator execution or
performance, chemistry relevance, physical WSE-3 execution, global
optimality, and repository-wide source closure.

The SHA-256 values of the complete JSON files, including their final newlines,
are listed in `ARTIFACTS.sha256`. The primary full receipt's internal hash
covers only the canonical ASCII JSON bytes of its `receipt` field and is:

```text
0c585c8b6d12d24322ea0666db40c9e8309166e0f6348d4168c4c965dd630291
```

The corresponding internal hash for the core-only receipt is:

```text
e9dc4ed589e2d906497d9ce20dce6163464811a1197f26c62f68d4f9e0aa4389
```