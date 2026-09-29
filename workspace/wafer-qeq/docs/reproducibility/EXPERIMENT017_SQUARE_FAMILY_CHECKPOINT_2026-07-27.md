# Experiment017 square strict-pair family checkpoint

Date: 2026-07-27  
Status: development-verified; prefreeze; no runtime, simulator, chemistry, or
device outcome

## Decision

The 3-by-3 Experiment017 packing witness is the base member of an infinite
square strict-pair family in the restricted four-state abstract
routing-and-batching model. The structural theorem covers every positive
integer `m`. Production source, candidate, exact-scheduler, and A1/A2 checks
are deliberately bounded to:

```text
m in {1,2,3}
payload p in {1,2}
batch capacity in {p,2p}
state in {II,AI,IA,AA}
```

This checkpoint supersedes the scalable-family TODO in
`EXPERIMENT017_STRICT_PAIR_INTEGRATION_CHECKPOINT_2026-07-27.md`; it does not
rewrite that historical base-instance checkpoint.

No workload was compiled for CSL, no runtime merge was observed, no Fabric
Simulator or physical WSE-3 result was opened, and no protected chemistry
graph was inspected in this integration.

## Family theorem

For `m>=1`, use a `(2m+1)`-by-`(2m+1)` mesh with:

```text
consumer t = (0,0)
source s0 = (m,m)
source s1 = (2m,m)

I0: (m,m)   -> (m,0)  -> (0,0)
A0: (m,m)   -> (0,m)  -> (0,0)
I1: (2m,m)  -> (2m,0) -> (0,0)
A1: (2m,m)  -> (0,m)  -> (0,0)
```

Every displayed segment expands into unit directed mesh edges. In state order
`II,AI,IA,AA`, directed cross-role overlap is:

```text
(m,0,0,2m)
```

For payload `p`, with objective order:

```text
(occupied_epochs,
 launched_batches,
 maximum_directed_link_batches,
 payload_word_hops,
 transit_resident_words)
```

the restricted four-state theorem is:

```text
capacity 2p:
  II    = (3m,4m,1,5mp,(5m-2)p)
  AI/IA = (3m,5m,1,5mp,(5m-2)p)
  AA    = (3m,3m,1,5mp,(5m-2)p)

capacity p:
  II/AA = (3m,5m,2,5mp,(5m-2)p)
  AI/IA = (3m,5m,1,5mp,(5m-2)p)
```

At capacity `2p`, `II` is a strict one-coordinate local minimum and `AA` is
the unique optimum of the registered four states. At capacity `p`, either
mixed state is already reachable by a one-coordinate improvement. The
constructive `3m`-epoch schedules require waiting, ordinary
transit-plus-transit packing in `II`, and local-plus-transit packing at `s0`
in `AA`.

The theorem is abstract. In particular, it does not prove that the compiler
or runtime can form those merged batches.

## Independent bounded replay

`tools/verify_experiment017_strict_pair_family.py` is a pure-standard-library
verifier. It imports neither the producer contract nor `waferqeq_compiler`.
It independently:

1. reconstructs every registered path and source record from integer `m`;
2. rejects any byte or field deviation from the closed record;
3. enumerates every non-idle fixed-path epoch action;
4. enforces distinct per-epoch sender and receiver resources while allowing a
   PE to send and receive on distinct resources;
5. permits same-link co-batching only when both payloads fit;
6. retains all componentwise-nondominated directed-link batch vectors after
   minimizing epochs and batches; and
7. compares the exact five-component objective against the structural
   formula.

One member receipt replays 16 cells. The registry receipt replays all 48
cells:

```text
3 m-values * 2 payloads * 2 capacities * 4 states = 48
```

The isolated CLI regression runs the verifier under `python -I`. The
independent results equal the production fixed-tree exact solver on all 48
cells.

## Bounded production behavior

For every registered `m` and both checked payloads:

- at capacity `2p`, A1 remains at `II` with no descent step;
- at capacity `2p`, A2 accepts one joint
  `pruned-xy,pruned-xy` move and reaches `AA`; and
- at capacity `p`, A1 and A2 finish with byte-identical paths and objectives.

The complete production candidate portfolio is not the same at every scale.
`congestion-priced-terminal-attachment` candidates appear at `m=2,3`, so the
capacity-`p` endpoints are:

| `m` | endpoint | role-0 family | role-1 family |
| ---: | --- | --- | --- |
| 1 | `IA` | `incumbent` | `pruned-xy` |
| 2 | `A0+C1` | `pruned-xy` | `congestion-priced-terminal-attachment` |
| 3 | `I0+C1` | `incumbent` | `congestion-priced-terminal-attachment` |

Therefore neither a closed two-candidate production portfolio nor a universal
capacity-`p -> IA` endpoint is claimed.

## Source and canonical bindings

| Artifact | SHA-256 |
| --- | --- |
| `experiments/017_a2_critical_pair_development/strict_pair_family_contract_v1.py` | `1035d660b2a604e7762fb58114e9fbf6d07bdb9d21e1c4118e482de1651c3f5c` |
| `tools/verify_experiment017_strict_pair_family.py` | `cfa510473aac11b52c4fd0b3880c0f8eaa50dc53460a00a56485ecf90b05e0d9` |
| `tests/test_experiment017_v3_strict_pair_family.py` | `61b36cf3dd92f4cc485bda3ef650d79d70f6edac54721cf62e6c337e29ea39c0` |
| `docs/paper/EXPERIMENT017_SQUARE_STRICT_PAIR_THEOREM_V1_2026-07-27.md` | `d05c5892beaf00081ca583656fca1c2ecfb076ac8d7e230c30524d5b563bb36b` |
| `experiments/017_a2_critical_pair_development/V3_DESIGN_PREFREEZE_PROTOCOL.md` | `342a7dda25638ac9783539fd907e31ff3c34ada9c7269093b09c67da6a99842d` |
| `experiments/017_a2_critical_pair_development/README.md` | `5102a3a15bce71f12b23129ccb84876ddb3888d28815da435b2c069e270e4fa3` |
| canonical member `m=1` | `68420d78bf760146fc49ba015c8fe4e1335a93318b7c3a90df53942743897f7a` |
| canonical member `m=2` | `8de649df248c58d1a3c29a4ef230fc0948b0001b22ae6602cdf79e4cc8534bb9` |
| canonical member `m=3` | `782e2db057432d9f53ad585241ada5762624b5e0e1a36d9b268ae0b1fd739cb8` |
| canonical family registry | `1935961345c774ae462740f37f0bf16defc207327a1f9b7a30f8af073fb43207` |

## Validation receipts

Focused family suite:

```text
45 passed in 11.76s
```

Focused integrated Experiment017 suite:

```text
162 passed in 16.25s
```

Repository-wide validation:

```text
1570 passed, 27 skipped in 341.11s
python -m ruff check .
All checks passed!
```

The 27 skips are the already identified Windows symlink/privilege and
POSIX/Linux-only boundaries. They are not Experiment017 family failures and
remain obligations for the registered Ubuntu no-skip lane.

## Claim boundary

This checkpoint establishes:

- an all-positive-`m` restricted-four-state structural theorem;
- exact canonical members for `m=1,2,3`;
- an authority-independent 48-cell fixed-path replay; and
- bounded production candidate and A1/A2 behavior for `m=1,2,3`, `p=1,2`.

It does not establish:

- runtime ordinary-transit or local-plus-transit merge support;
- an executable production-bound matched sham;
- a homologous Fabric Simulator activity endpoint or a cycle effect;
- occurrence or enrichment in source-exact chemistry-derived QEq graphs;
- end-to-end QEq acceleration; or
- physical WSE-3 correctness or performance.

## Immediate next gates

1. Freeze and implement the deterministic finite parent/lift catalog without
   schedules or outcome-based selection.
2. Implement the two-phase, source-independent QEq occurrence-catalog
   contract and qualify it only on synthetic v2 fixtures.
3. Close G0 and obtain sealed C0/C1 parent, partition, and source-custody
   manifests before opening protected chemistry graphs.
4. Prove runtime terminal-as-transit legality and both modeled merge modes.
5. Freeze an executable matched control and one homologous simulator activity
   endpoint, or remove those claims prospectively.
6. Complete the Ubuntu no-skip and generic-CSL gates.
7. Run isolated Fabric Simulator experiments only after all preceding
   activation gates pass.
8. Treat physical WSE-3 as a later, separately frozen validation level.
