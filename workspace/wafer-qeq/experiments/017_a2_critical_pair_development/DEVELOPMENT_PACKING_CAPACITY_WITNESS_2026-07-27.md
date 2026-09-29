# Development packing-capacity witness

Date: 2026-07-27  
Status: development mechanism audit; permanently evidence-ineligible

## Boundary

This record preserves a historical pre-registration design calculation and
its later successor disposition. It is not a Stage-F feasibility result,
confirmatory observation, Fabric Simulator measurement, or WSE-3 result. It
must not enter prevalence, effect-size, confidence-interval, or performance
claims. No file was produced by the in-memory calculation itself.

The original 3-by-2 calculation was used only as historical design input. Its
same-source geometry is not a valid one-atom-per-PE QEq bridge, and its
prospective matched quartet is withdrawn. Any later confirmatory study must
use new case IDs, a frozen source closure, literal selected tables, and a
separately reviewed protocol.

## Exact development instance

The mesh is 3 by 2 with row-major serialization:

```text
0 1 2
3 4 5
```

Both demands have payload one:

```text
value 0: source 0, remote terminal 4
value 1: source 0, remote terminal 5
```

The fixed trees are:

```text
I0 = ((0,1), (1,4))
A0 = ((0,3), (3,4))

I1 = ((0,1), (1,2), (2,5))
A1 = ((0,3), (3,4), (4,5))
```

Each role preserves its edge count and terminal depth under `I -> A`. Every
II/AI/IA/AA state has five value-edge transfer events, five payload word-hops,
and three transit-resident words. `A0` and `A1` create the two-edge shared path
`0 -> 3 -> 4`; neither mixed state contains a shared directed edge.

Both abstract profiles have:

```text
slots_per_epoch                    1
max_outgoing_batches_per_pe_slot   1
max_incoming_batches_per_pe_slot   1
max_resident_words_per_pe          4
receiver:recv0 capacity            1
sender:send0 capacity              1
```

Only `max_batch_words` differs:

- packing enabled: `2`;
- packing disabled: `1`.

## Exact development outputs

The objective tuple is, in lexicographic order:

```text
(occupied_epochs,
 launched_batches,
 maximum_directed_link_batches,
 payload_word_hops,
 transit_resident_words)
```

| State | Packing enabled (`2p`) | Packing disabled (`p`) |
| --- | --- | --- |
| II | `(3,4,1,5,3)` | `(3,5,2,5,3)` |
| AI | `(3,5,1,5,3)` | `(3,5,1,5,3)` |
| IA | `(3,5,1,5,3)` | `(3,5,1,5,3)` |
| AA | `(3,3,1,5,3)` | `(3,5,2,5,3)` |

Every solve returned `optimal`. With packing enabled, AA strictly improves on
II and neither constituent single move improves on II. With packing disabled,
the AA advantage disappears. This is a development witness for an
architecture-facing batching mechanism, not evidence that the pattern is
prevalent or faster on Fabric Simulator or WSE-3.

## Historical disposition of the 3-by-2 motif

The two values above both have source PE 0. Under the current injective
one-atom-per-PE QEq mapping, distinct atom values have distinct source PEs.
Colocating atoms would change placement, memory, endpoint pressure, and the
scheduling problem; it cannot rescue this motif as evidence for the current
chemistry mapping.

The exact abstract tuple table remains a valid historical development record
for the source-bound code listed below. It is permanently evidence-ineligible
and supplies no chemistry-occurrence, production-compiler, Fabric Simulator,
or WSE-3 claim.

## Source binding at calculation time

| Source | SHA-256 |
| --- | --- |
| `tests/test_a2_two_value_neighborhood.py` | `666a2107665c92203f001cf6f1f692cf8f23f33a4305801678533542dfd770ef` |
| `src/waferqeq_compiler/a2_activation.py` | `ff6be4e607baaebf8ffc70b559790ad0debcce2a17ab72940ee6911c445b0f7b` |
| `src/waferqeq_compiler/a2_joint_optimizer.py` | `ec01a2a4c7d6d1f8bca05fd39c5e2ec4c65712cea624c983baa71c206d8af8bc` |
| `src/waferqeq_compiler/a2_objective.py` | `5159c668d8f42d58006168d69485a800c9170bda051124b26d250595e34a5b06` |
| `src/waferqeq_compiler/a2_semantic_encoding.py` | `bb45168130a2b8b192171b55ad819d5f687f62b0274255673a27b80d0524de18` |
| `src/waferqeq_compiler/exact_fixed_tree.py` | `d23a7399b5a473d7be4c86351ee11cc369664e0b3028d7241011791003a66dc0` |
| `src/waferqeq_compiler/lexicographic_fixed_tree.py` | `dc602225114fcf88dfdb116e09d67cf7397b1138efdc4ab99a93e7fe37628626` |
| `src/waferqeq_compiler/ir.py` | `6aea6cc120137d1ef5442360501c1c4dc53850d9a2a20c5b36491b5b50e3b4b9` |
| `src/waferqeq_compiler/verify.py` | `3295c66e78fab9a2b238e9313f808a883a70d890ab7e0d4217ace3754f55a91a` |

The calculation used `_packing_synergy_case`,
`open_development_optimizer_scope`,
`generate_development_tree_candidates`,
`solve_fixed_tree_lexicographic_exhaustive`, and
`evaluate_a2_objective`. Internal frontier counters were not recorded and
must not be reconstructed from memory.

## Exact 3-by-3 successor regression

The current strict-pair successor uses a 3-by-3 mesh, distinct sources, and a
common consumer/compiler terminal:

```text
s0 = (1,1), t = (0,0)
I0 = (1,1) -> (1,0) -> (0,0)
A0 = (1,1) -> (0,1) -> (0,0)

s1 = (2,1), t = (0,0)
I1 = (2,1) -> (2,0) -> (1,0) -> (0,0)
A1 = (2,1) -> (1,1) -> (0,1) -> (0,0)
```

In state order II, AI, IA, AA, directed overlap counts are `1,0,0,2`.
Every state has five transfer events, \(5p\) payload word-hops, and \(3p\)
transit-only resident words. The regression-tested exact tuples are:

| \(p\) | Batch capacity | II | AI | IA | AA |
| ---: | ---: | --- | --- | --- | --- |
| 1 | `2p=2` | `(3,4,1,5,3)` | `(3,5,1,5,3)` | `(3,5,1,5,3)` | `(3,3,1,5,3)` |
| 1 | `p=1` | `(3,5,2,5,3)` | `(3,5,1,5,3)` | `(3,5,1,5,3)` | `(3,5,2,5,3)` |
| 2 | `2p=4` | `(3,4,1,10,6)` | `(3,5,1,10,6)` | `(3,5,1,10,6)` | `(3,3,1,10,6)` |
| 2 | `p=2` | `(3,5,2,10,6)` | `(3,5,1,10,6)` | `(3,5,1,10,6)` | `(3,5,2,10,6)` |

For both \(p=1\) and \(p=2\), the current registered development generator
emits exactly one `pruned-xy` alternative for each focal role. At `2p`, A1
remains at II with no descent step while A2 reaches AA in one paired move; the
independent certifier accepts both results. At `p`, A1 and A2 both finish at
the same canonical IA state with objective `(3,5,1,5p,3p)`.

These are exact bounded abstract scheduler/optimizer facts. They are not a
Fabric Simulator run, do not establish occurrence in complete QEq demand
graphs, and make no WSE-3 performance claim.

Current regression bindings:

| Source | SHA-256 |
| --- | --- |
| `tests/test_experiment017_v3_strict_pair_optimizer.py` | `c3b88114baae06818552ed525e139f7167bd430493e760dacec1c25276d9d8d3` |
| `experiments/017_a2_critical_pair_development/motif_contract_v1.py` | `5c86b0edacec55033f36f72665e4d2be3b9d534fa0cbc6408c4bc0f0f76619ee` |

## Withdrawn prospective quartet and 4-by-5 structural control

The historical proposal required each selected parent scaffold to supply a
complete 2 by 2 matched quartet:

1. shared-detour main with `max_batch_words=2p`;
2. shared-detour main with `max_batch_words=p`;
3. equal-hop overlap-broken sham with `max_batch_words=2p`; and
4. equal-hop overlap-broken sham with `max_batch_words=p`.

Across the capacity intervention, only `max_batch_words` may change. Main and
sham must match workload, incumbents, candidate portfolio and order,
per-role I/A edge counts, terminal depths, total events, word-hops, transit
words, slots, endpoints, named resources, and resident capacity. A nuisance
mismatch is structural failure, not a covariate adjustment.

Those requirements remain useful design desiderata, but this proposal is not
active. The later 4-by-5 source contract realizes a structural main/sham
contrast with overlap vectors `0,0,0,2` and `0,0,0,0`, equal four-hop role
lengths, eight events, eight unit-payload word-hops, and transit proxy six.
It explicitly records:

```text
essential_pair_claimed = false
a2_over_a1_advantage_claimed = false
optimizer_critical_pair_status = unresolved
current_production_generator_presence_claimed = false
```

A separate development replay, not part of the structural contract, found
that the unilateral 4-by-5 states scientifically tie II and the executable
selection-byte tie-break can reach AA through sequential one-value moves.
The current generator also does not emit its balanced sham pair. It is
therefore a structural/source-only control, not an optimizer critical pair.

Structural-control bindings:

| Artifact | SHA-256 |
| --- | --- |
| canonical 4-by-5 structural record | `adada9f2894ffa1261ab719a5f4152706b8bd051eb72cd1d5215d85ad099c1d9` |
| `packing_matched_control_contract_v1.py` | `7847bac3b3a3109431bd2a76aaa7cf61ae44a7d779eb7f6f302ec8204d91c791` |
| `test_experiment017_v3_packing_matched_control.py` | `3440108d7c47921bf50b5787945323d869df1b3f31fcf05e228393e5b0f8d176` |

No confirmatory, Fabric Simulator, or hardware run is authorized by this
historical record or the structural control.
