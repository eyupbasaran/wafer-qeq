# Experiment 017 rectilinear and occurrence successor checkpoint

Date: 2026-07-27

Status: development-verified and prefreeze. No CSL program, Fabric Simulator
outcome, protected chemistry occurrence, chemistry performance result, or
physical WSE-3 result is claimed.

This checkpoint extends, and does not rewrite,
`EXPERIMENT017_SQUARE_FAMILY_CHECKPOINT_2026-07-27.md`. It binds four new
development layers:

1. an exact rectilinear strict-pair theorem and finite registry;
2. an authority-independent verifier for every registered abstract cell;
3. a reproducible production-source candidate/optimizer probe;
4. a pre-C0 chemistry-occurrence contract plus bounded device-IR lowering
   tests.

These layers remain separate. Passing one does not activate the next.

## 1. Rectilinear strict-pair theorem

For positive integers `a,b,c,p`, define:

```text
D = 2a+b+2c
R = a+b+c
```

The canonical mesh has width `a+b+1` and height `2c+1`, with common consumer
`(0,0)` and distinct sources `(a,c)` and `(a+b,c)`. Each source has a YX
incumbent and XY alternative shortest path.

In state order `II,AI,IA,AA`, the directed-overlap signature is:

```text
(a,0,0,a+c)
```

For objective order:

```text
occupied epochs
launched batches
maximum directed-link batches
payload word-hops
transit-resident words
```

the exact restricted-model objectives are:

```text
capacity 2p:
  II = (R,a+b+2c,1,pD,p(D-2))
  AI = (R,D,1,pD,p(D-2))
  IA = (R,D,1,pD,p(D-2))
  AA = (R,R,1,pD,p(D-2))

capacity p:
  II = (R,D,2,pD,p(D-2))
  AI = (R,D,1,pD,p(D-2))
  IA = (R,D,1,pD,p(D-2))
  AA = (R,D,2,pD,p(D-2))
```

Thus `II` is a strict one-coordinate local minimum at capacity `2p`, while a
joint move reaches `AA`. The unilateral batch penalty is `a`, the coordinated
gain is `c`, and the second-order batch interaction is `-(2a+c)`.

The square family is the subfamily `a=b=c=m`.

## 2. Finite registry and independent replay

The finite registry contains every positive triple satisfying:

```text
2a+b+2c <= 16
```

This gives 112 parents. The outcome-blind 36-parent core uses:

```text
a+c in {2,4,6}
b in {1,ceil(B/3),ceil(2B/3),B}, where B=16-2(a+c)
```

Payloads `p in {1,2}`, capacities `p,2p`, and the four states produce 1,792
registered abstract cells.

The independent verifier:

- imports neither the producer nor `waferqeq_compiler`;
- reconstructs the exact closed registry;
- independently enumerates synchronous fixed-path actions;
- rejects duplicate keys, unknown keys, Boolean/integer confusion,
  noncanonical JSON, non-ASCII, nonfinite values, and oversized inputs;
- checks input size before reading in the CLI; and
- emits a canonical receipt with no runtime or chemistry claim.

Canonical registry:

```text
bytes   628797
sha256  5744c35ffc0f34bae6a342ab94aa388cdd64f8b4405950f8db8e46acf282ec79
```

Independent verification receipt:

```text
members       112
core parents   36
cells        1792
receipt sha256 4264a6674aa08b212ec872a4b0b0e53a273bc7bd65ba2a14c6e4a4c19711c3fc
```

The producer's direct member and registry verifiers also reject unknown keys.
That hardening did not change the canonical registry bytes.

## 3. Production-source development probe

The reproducible probe invokes the current production Python candidate
generator and exact development optimizer. It does not invoke CSL, a runtime,
Fabric Simulator, chemistry input, or WSE-3 hardware.

The primary comparisons are representation-invariant scientific objective
vectors. Literal path labels and canonical schedule bytes are recorded
separately as tie diagnostics.

The durable `--full` receipt audits candidate construction for all 112 parents
and replays 144 optimizer cells over the 36-parent core:

```text
capacity 2p, A1 scientific tuple equals registered II: 72/72
capacity 2p, A2 scientific tuple equals registered AA: 72/72
capacity p,  A1 and A2 scientific tuples agree:          72/72
```

No parent was removed or replaced.

At capacity `2p`, A1 returns literal `II` for all 36 parents at both payloads.
A2 returns literal `AA` for 33 and a canonically preferred tied `C0+C1` state
for:

```text
(a,b,c) = (2,1,2), (2,1,4), (3,1,3)
```

Every tied state has the same scientific tuple as literal `AA`.

At capacity `p`, A1 and A2 schedule bytes agree for 35 of 36 parents. For
`(2,1,4)`, A1 returns `I0+C1`, A2 returns `C0+Y1`, and their scientific tuples
remain equal at both payloads. This exception is retained as a diagnostic.

The representation-invariant statements are the only zero-failure
development checks. A later freeze must review this endpoint definition
before any evidence-eligible run. Equal source objectives do not imply equal
runtime behavior.

Primary full receipt:

```text
file bytes              472459
whole-file sha256       1b267b62107612eb25390a6cd1af4b92663740716d244c5a1a78335f0cd2edbc
internal receipt sha256 0c585c8b6d12d24322ea0666db40c9e8309166e0f6348d4168c4c965dd630291
```

The receipt explicitly sets false claims for runtime equivalence, Fabric
Simulator execution and performance, chemistry relevance, physical WSE-3,
global joint optimality, and repository-wide source closure.

## 4. Bounded device-IR lowering

The exact `m=1` `II` and `AA` schedules lower and verify against a synthetic
device-image contract.

The test exercises:

- transit-slot plus transit-slot packing; and
- resident-value plus transit-slot packing.

This proves that the current generic device-IR allocator and verifier can
represent those two source patterns for the bounded fixtures. It does not:

- extend automatically to all 112 parents;
- compile generic CSL;
- bind a real compiler image;
- prove runtime retention, merge, or unpacking semantics;
- expose packet, flit, routed-batch, or link-activity counters; or
- establish a cycle or throughput result.

## 5. Pre-C0 chemistry-occurrence contract

The source-independent occurrence contract defines:

- an immutable identity-only parent/lift plan followed by a source-bound
  occurrence receipt;
- whole-parent partitioning;
- explicit-integer-v2 admission;
- a graph-blind ascending-atom near-square rank-grid lift;
- eight D4 verification children, deduplicated without treating them as
  independent samples;
- exact common-neighbor/common-suffix witnesses;
- integer counts and rational numerator/denominator metrics;
- degree/element/distance-label graph null semantics;
- placement and element-stratified placement null semantics; and
- deterministic failure precedence.

The contract contains no protected parent row, graph, occurrence outcome,
compiler result, simulator result, or device result. Synthetic tests
independently brute-force the witness metrics over all D4 actions.

Real activation is deliberately refused while these nine fields remain null:

```text
graph_null_replicate_count
placement_null_replicate_count
periodic_distance_bin_grid
graph_swap_proposal_budget
graph_swap_mixing_diagnostic
graph_swap_mixing_floor
domain_separated_seed_registry
suffix_pair_fraction_practical_effect_floor
suffix_edge_mass_practical_effect_floor
```

Activation also requires the real exporter/raw-source verifier, sealed
acquisition and whole-parent partition manifests, ordered frame slots,
schemas, builders, an independently implemented occurrence verifier, complete
source closure, and an external activation receipt.

## 6. Artifact bindings

| Artifact | SHA-256 |
| --- | --- |
| `experiments/017_a2_critical_pair_development/rectilinear_strict_pair_family_contract_v1.py` | `656f1e65d79610931cd2acb73db58451a101a77c7790f49e8a5349b2fcc12b5d` |
| `tools/verify_experiment017_rectilinear_strict_pair_family.py` | `7ba78e259ef77f53623ee51e40aed89a4854de6b137e1e5a3cb25a3728fc624e` |
| `tests/test_experiment017_rectilinear_strict_pair_family_v1.py` | `6153b09c5926c327c353513a4c55d79523d8a25885f7bee763e328130427dc0a` |
| `docs/paper/EXPERIMENT017_RECTILINEAR_STRICT_PAIR_THEOREM_V1_2026-07-27.md` | `371589fb8135a2b8a321c711d4bba3b728876a9905846e3fa4bebff9427bb2c6` |
| `tools/run_experiment017_rectilinear_production_probe.py` | `40d26264de686abdb25447e65992cd4de2019356e2bf3a44afbd810c551ccddc` |
| `tests/test_experiment017_rectilinear_production_probe.py` | `8bce1dd1018f56e379a53be91e89712f44f565e96b80fff3279056c67b92b1e3` |
| `tests/test_experiment017_v3_runtime_merge_lowering.py` | `c68140bd5fbdc24e49f6d9254e98d23b60f035fd362cc6ced060274ec272a5d8` |
| `experiments/017_a2_critical_pair_development/chemistry_occurrence_contract_v1.py` | `0c2c2fb9d872499043110d5ba5e5721c1021e64d2272ceb2c03280490d4180b4` |
| `tests/test_experiment017_chemistry_occurrence_contract_v1.py` | `6a26f1631153937048992bacde4002a7ab27a6b092097b0eb8a1b199249fd434` |
| `docs/paper/qeq-packing-occurrence-catalog-v1-prefreeze.json` | `307a13263f7a50f1c70dcda245a5a97c04d302d8266f84492202126d7e5202cd` |
| `docs/paper/QEQ_PACKING_OCCURRENCE_CATALOG_V1_PREFREEZE.md` | `fb6f4bfd326ff86094caf9ebbeddc6d4febdb7455dfefd9809d76cc8c6315125` |
| `evidence/experiment017-rectilinear-development-20260727/rectilinear-production-full-receipt.json` | `1b267b62107612eb25390a6cd1af4b92663740716d244c5a1a78335f0cd2edbc` |
| `evidence/experiment017-rectilinear-development-20260727/rectilinear-production-core-receipt.json` | `a037f1146556f45dc51904febdad45af4a8b02a934899cf0c99b1fcf70165eea` |

## 7. Validation

Focused gates:

```text
rectilinear registry/verifier: 42 passed
device-IR lowering + chemistry contract: 38 passed
production probe: 4 passed, 1 explicit slow/manual skip
manual all-112/full production receipt: passed
```

Repository-wide host validation:

```text
python -m ruff check .
All checks passed

python -m pytest -q
1654 passed, 28 skipped in 348.12s

git diff --check
passed
```

The 28 skips are Windows/POSIX/Linux-only cases plus the explicit manual
production replay. The manual replay was run separately and is bound above.

## 8. Current blockers

### G0 repository and custody

The repository has no first commit, no configured remote, and no selected
root project license. Owner-supplied author identity, release choices,
third-party disposition, PI/institution contact, a reviewed staged inventory,
an approved annotated G0 tag, and a pushed immutable baseline remain required.

Development source work may continue. Evidence-eligible execution may not.

### Protected chemistry activation

No protected graph may be opened under the occurrence protocol until G0, C0
source authority, acquisition/partition/frame manifests, all nine activation
parameters, schemas, builders, the independent verifier, and external review
are complete.

### Runtime and simulator access

The bounded device-IR representation check is not a runtime check. Generic CSL
compilation, Linux no-skip qualification, real image binding, packetization,
merge/unpack semantics, and a preregistered homologous activity endpoint remain
open.

At this checkpoint, the last known simulator host did not accept TCP
connections on port 22. This is an operational observation, not a scientific
result. The host address is intentionally omitted from the public record.

### Physical WSE-3

No physical WSE-3 allocation is currently bound. Simulator evidence, if later
obtained, must remain labeled as simulator evidence.

## 9. Immediate next slice

1. Close G0 with owner-supplied license, Git identity, remote, and custody
   decisions.
2. Externally review and freeze the representation-invariant production
   endpoint rule, retaining all canonical ties as diagnostics.
3. Implement the occurrence plan/receipt schemas, synthetic null generators,
   and an authority-independent occurrence verifier while protected inputs
   remain closed.
4. Extend the device-IR lowering gate across the selected parent set and bind
   generated CSL, real image contracts, and runtime packetization.
5. Restore isolated simulator access, run Linux/generic-CSL qualification, and
   select the homologous mechanism endpoint before timing visibility.
6. Execute the capacity interaction under isolated Fabric Simulator
   conditions, then test complete-QEq numerical parity and chemistry-derived
   occurrence without treating frames or D4 children as independent parents.
7. Pursue a separately frozen physical WSE-3 validation after simulator
   mechanism and correctness gates pass.

Until those gates clear, the strongest safe conclusion is an exact abstract
strict-pair family with independently verified finite instances, robust
production-source objective behavior, bounded synthetic device-IR
representability, and an inactive source-independent chemistry-occurrence
protocol.
