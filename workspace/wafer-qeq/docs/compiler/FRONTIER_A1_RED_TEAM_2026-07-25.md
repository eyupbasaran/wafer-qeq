# Frontier scheduler A1 red team

Date: 2026-07-25

Status: independent read-only review completed. No emitted-schedule soundness
bug was found: every successful result is replayed by the independent v1
schedule verifier. A1 is nevertheless an incomplete heuristic and is not yet
scalable enough for the paper claim.

## 2026-07-26 A1.1 remediation verdict

A1.1 fixes both red-team quality gaps:

- exact/capped capacity packing reduces the heterogeneous one-link fixture
  from three epochs to the exact two; and
- the backward portfolio with stagewise b-matching and a reverse-urgency arm
  reduces the edge-coloring fixture from four epochs to the exact three.

On frozen M4 it preserves the exact fixed-tree epoch optimum of 19 and reduces
the selected schedule from A1's 2,084 batches to 962. The result is selected
over ten verified attempts spanning requested horizons 19 through 23 and two
admission policies. The safe fixed-tree batch lower bound is 590, so the audit
does not claim batch optimality.

The result contract now fails closed on workload, abstract-profile, tree-set,
schedule, verification, lower-bound, and precedence-certificate transplants.
The precedence proof is independently rebuilt and replayed, including empty
schedules and coherent-forgery regressions. The scoped final core audit found
no remaining P0/P1 issue. Experiment 013 v2 evidence SHA-256 is
`12433d9c271ec72b2637ecb7d1ba5e14de8c521f671bfe7ab39aa227e44ae70f`.

The original scaling finding remains open. A1.1 must not be called scalable
until A1.2 removes the repeated packing, matching, and long-chain quadratic
paths and passes deterministic work/memory doubling gates.

## Findings

### Cross-link admission gap

A deterministic 3x2, ten-value, unit-payload fixed-tree instance has exact
optimum three epochs. A1 returns a verified four-epoch schedule because its
ordered sender/receiver admission is a greedy maximal matching rather than a
maximum or horizon-preserving bipartite b-matching.

- workload SHA-256:
  `4805254db73352559e3ced61f72f5e55751303da9045c686d356af1d29a0e206`
- A1 schedule SHA-256:
  `856458ea14a0ea5d7be23e9a3fefaad409d7e8cef76f53573d328c7ec2bef33a`
- exact three-epoch schedule SHA-256:
  `36d2a0a98dea7c680d75b1d6a1132b3cc89e6d4f725ae0c16b9c0309834f97a5`
- exact certificate SHA-256:
  `6c0eb9e2687bce5cf6baa2cc094cc44b1ceafd59b9e5fec54d639add4653fffe`

### Heterogeneous-payload packing gap

For six one-hop payloads `(6, 5, 3, 2, 2, 2)` and capacity ten, A1's bounded
greedy candidates use three batches while an exact partition uses two:
`(6,2,2)` and `(5,3,2)`.

- A1 schedule SHA-256:
  `5e85af3d3ac606ea02dd217b560775dd2bb77eea212d3333a6bbb60091357bee`
- exact two-epoch schedule SHA-256:
  `4e8de998537144bcc85099a9dac716e6414cce06ca06418b3cfe053e7017e6d4`
- exact certificate SHA-256:
  `58936a9e03c9749c2047ec113080c234fd8ee15b6cdbce0f9677038bd3ac6139`

### Scaling gap

The current implementation rebuilds and sorts the remaining frontier on each
epoch/slot and rebuilds the operation DAG on each horizon attempt. A
single-link diagnostic was consistent with quadratic growth:

| operations | diagnostic host seconds |
| ---: | ---: |
| 200 | 0.028 |
| 400 | 0.089 |
| 800 | 0.322 |
| 1,200 | 0.675 |
| 1,600 | 1.152 |
| 2,400 | 3.494 |

These are local diagnostic timings, not performance evidence.

### Evidence-schema gaps

- A fault-injected lower bound larger than a verified incumbent was not
  rejected.
- Search-audit dataclasses accepted contradictory feasible records.
- Failure traces labeled every missed operation endpoint as a blocker even
  when the resource was unused.

The first remediation adds fail-closed bound checks, stronger audit
invariants, accurate missed-operation naming, and permanent adversarial tests.

## Required A1.1 algorithm

1. Cache the verified tree report and operation DAG across attempts.
2. Maintain incremental indegrees and per-link ready queues.
3. Replace greedy link admission with deadline-aware bipartite b-matching or
   bounded augmenting-path repair.
4. Use capacity-bounded subset-sum/knapsack candidates for heterogeneous
   payloads.
5. Add an ALAP/backward construction and epoch-preserving local repair so
   ready values may wait to co-pack without violating causal tails.
6. Compare lexicographically by epochs, then calibrated device cost, batches,
   word-hops, memory, and canonical digest.

A1.1 must fix both tiny counterexamples, remain deterministic, preserve the
M4 19-epoch optimum, and reduce M4 to at most the 1,406 batches in the prior
epoch-optimal witness. The research target is at most 1,000 batches. Neither
threshold treats 1,406 as a proven minimum batch count.
