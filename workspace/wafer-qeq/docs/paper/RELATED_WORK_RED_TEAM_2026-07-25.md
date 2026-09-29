# WaferQEq related-work red team

Date: 2026-07-25

Status: mandatory novelty boundary for the acceptance plan. This is a scope
audit, not a literature-review completeness claim.

## New forcing function

Luczynski et al. released *Unstructured Hydrodynamics on Spatial Dataflow
Architectures: A Joint Code and Data Decomposition Approach* on 2026-07-21.
It maps LULESH to Cerebras, jointly selects code and data decomposition with
communication and memory models, uses a space-filling-curve mapping for 3D
face neighbors, supplies a reusable XY/Z communication library and CSL code
generation, and evaluates on physical CS-2.

Primary source: <https://arxiv.org/abs/2607.18650>.

This removes several tempting claims. WaferQEq cannot claim the first
unstructured WSE application, the first systematic joint decomposition, the
first WSE communication model, the first space-filling-curve WSE mapping, or
the first generated CSL for a non-stencil scientific application.

The paper does not appear to solve WaferQEq's proposed center. Its exchange is
a regular six-face pattern induced by a structured 3D decomposition. XY and Z
rounds are sequential and use fixed route/filter protocols. It does not choose
arbitrary per-value terminal sets, multicast trees, co-traveling payload packs,
or causal epochs jointly, and it does not provide exact-gap schedule
certificates. That distinction must be demonstrated experimentally, not merely
asserted.

A second forcing function is Sun et al., *Maximizing Parallel Execution of
Series-Parallel Task Graphs for Safety-Critical Embedded Control*, released
2026-06-30. It formulates precedence-safe compatible batching as weighted
clique partitioning, enforces acyclicity after batch contraction, and uses a
Lagrangian candidate-column heuristic with feasibility repair before lowering
an FPGA control case study to HDL.

Primary source: <https://arxiv.org/abs/2606.31481>.

This removes any generic claim that precedence-aware batching, contracted-DAG
legality, clique-partition formulations, Lagrangian batch pricing, or
batch-plan lowering to spatial hardware is new. Its model is nevertheless not
CMPS: it assumes series-parallel task precedence, a globally sequential batch
stream, pairwise compatibility, sufficient compute units, and batch cost equal
to the slowest task. It does not choose multicast trees, schedule concurrent
link-local batches, enforce variable-payload link capacity and per-PE network
resources, or model readiness created by multi-hop value propagation. Those
differences are candidate novelty only until the strongest adapted method is
implemented as an equal-budget control.

The broader scheduling boundary is older still. Cheng, Yuan, and Yang study a
single parallel-batch machine with precedence constraints, release dates, and
identical processing times, including polynomial cases and makespan results.
That work rules out any novelty language based merely on adding precedence or
release times to capacity-limited batches. It does not model simultaneous
directed-link machines, multicast propagation that creates readiness, tree
selection, variable payload word capacity, or per-PE network resources.

Primary source: <https://doi.org/10.1016/j.cor.2003.09.001>.

## Nearest-work capability matrix

| Work | Capability already established | Consequence for WaferQEq |
| --- | --- | --- |
| Santos et al., SC 2024 | Physical WSE molecular dynamics, one atom per PE, remapping, neighborhood communication, end-to-end EAM performance | Do not claim first WSE chemistry/MD or atom-per-PE mapping; use its square-neighborhood design as a control |
| SPADA, 2025 | WSE spatial-dataflow language, formal semantics, routing/resource management, and multi-level CSL lowering | Do not claim first WSE language, IR, correctness semantics, or compiler; expose CMPS as a specialized optimization/lowering pass or interoperable IR boundary |
| MACH, 2025 | System-level spatial-dataflow VM/compiler with data and code layout for WSE, demonstrated on dense tensor programs | Do not claim first code/data-aware spatial compiler or general high-level WSE lowering |
| Luczynski et al., 2026 | Joint code/data decomposition, analytical communication and memory model, SFC-based 3D neighbor mapping, communication library, generated CSL, and physical CS-2 LULESH results | Add its model and mapping as mandatory baselines; claim only arbitrary irregular terminal-set multicast and the tree/pack/causality coupling it omits |
| Kapre and DeHon, 2011 | Offline sparse-graph traffic compilation with load balancing, placement, fanout routing, and synchronization | Do not claim those ingredients separately; show a new objective, WSE resource contract, packing-precedence phenomenon, and stronger certificates |
| Haeupler, Hershkowitz, and Wajc, ICALP 2021 | Near-optimal store-and-forward schedules for simultaneous multicasts on given trees, including congestion/dilation theory and multicast lower bounds | Do not claim first fixed-tree multicast scheduling or congestion/dilation analysis; isolate variable-payload co-packing, tree choice, WSE resources, and packing-induced cross-value precedence |
| Zhuang et al., MLSys 2023 | Many-to-many multicast formulation for cross-mesh resharding, broadcast selection, sender load balancing, task ordering, exact search, and scalable scheduling | Do not claim first many-to-many multicast optimizer or joint load-balance/schedule system; implement its broadcast/load-balance/order decomposition as a control |
| Cheng, Yuan, and Yang, 2005 | Parallel-batch-machine scheduling with precedence constraints, release dates, capacity, and makespan/regular objectives | Do not claim novelty from precedence-constrained capacity batching alone; isolate the concurrent mesh-link, multicast-readiness, variable-payload, and WSE-resource coupling |
| Sun et al., 2026 MPE | Precedence-safe compatible batch selection, contracted-DAG acyclicity, weighted clique partitioning, Lagrangian candidate pricing/repair, and FPGA-oriented lowering | Do not claim first precedence-aware batching or batch-contraction legality; adapt its candidate generation and pricing to fixed-tree CMPS as a mandatory control |
| TACCL, TACOS, PCCL, and ForestColl | Topology-aware synthesis or theoretically optimal scheduling for collective patterns on accelerator fabrics | Do not compare only with vendor defaults; include the strongest expressible synthesized collective and explain why arbitrary terminal-set persistent traffic is outside or inside each tool's domain |
| Near-Optimal Wafer-Scale Reduce, 2024 | Modeled and optimized WSE collective communication with physical evaluation | Do not compare only with naive collectives; include the best available reduction/collective implementation where legal |

Primary sources:

- <https://arxiv.org/abs/2405.07898>
- <https://arxiv.org/abs/2511.09447>
- <https://arxiv.org/abs/2506.15875>
- <https://arxiv.org/abs/2607.18650>
- <https://doi.org/10.1155/2011/745147>
- <https://doi.org/10.4230/LIPIcs.ICALP.2021.78>
- <https://proceedings.mlsys.org/paper_files/paper/2023/hash/a42cbafcabb6dc7ce77bfe2e80f5c772-Abstract-mlsys2023.html>
- <https://doi.org/10.1016/j.cor.2003.09.001>
- <https://arxiv.org/abs/2606.31481>
- <https://arxiv.org/abs/2111.04867>
- <https://arxiv.org/abs/2304.05301>
- <https://arxiv.org/abs/2606.07019>
- <https://arxiv.org/abs/2402.06787>
- <https://arxiv.org/abs/2404.15888>

## Novelty thesis that survives today

The defensible center is not generic WSE compilation or unstructured
scientific mapping. It is:

> Certifying joint selection of arbitrary irregular multicast trees,
> co-traveling small-payload packs, and strict causal epochs on a wafer-scale
> mesh, lowered to a compact terminal-deposition primitive and evaluated on
> persistent sparse workloads.

Three pieces must all survive review:

1. **CMPS-specific formal coupling.** CMPS has a precise decision problem, independent
   verification, strong NP-completeness, exact tiny solvers, and a proved
   unbounded gap for batch-count-first packing. The distinction from
   simultaneous-multicast packet routing is indivisible variable-payload
   co-packing: grouping two ready-at-different-times value-edge operations can
   merge their precedence chains while other link batches execute concurrently.
   This is not a claim that precedence-aware batching or contracted-DAG
   legality is new. A generic ILP alone is not a contribution.
2. **A stronger compiler result.** The scalable method must beat equal-budget
   SFC, congestion-model, shortest-path, square-neighborhood, and Kapre-style
   decoupled controls because it models packing-induced precedence, not because
   it received better placement or more tuning.
3. **Device correspondence.** IR v2 and a generic CSL terminal-deposition
   engine must bind abstract operations to colors, routes, tasks, queues, DSRs,
   buffers, descriptors, storage lifetimes, compiler receipts, and functional
   simulator output. Physical claims require physical WSE-3 evidence.

Persistent QEq is the flagship stressor, not the formal novelty: it supplies
evolving irregular terminal sets, repeated `k=2` SpMVs, and an amortization
window. Two non-QEq persistent small-k families are needed to show that the
compiler mechanism is not a chemistry-specific trick.

## Baselines added by this audit

The evaluation must add a Luczynski-style arm with:

- space-filling-curve decomposition;
- fixed sequential XY/Z or nearest-neighbor exchange where expressible;
- the Spatial Computer communication terms for contention, dependent
  distance, aggregate distance per link, algorithmic depth, and router cost;
  and
- the same memory and host-time budget as the proposed compiler.

It must also retain SPADA/manual explicit streams, Kapre-style placement plus
fanout routing, Santos-style square neighborhoods, exact unicast, streamed
sparse transport, an unbatched simultaneous-multicast scheduler, a
Zhuang-style broadcast/load-balance/order pipeline, a Sun-style
candidate-batch/Lagrangian-pricing pipeline adapted to the same fixed trees
and budget, and the strongest legal SDK or synthesized collective.

## Refutation tests

The central compiler claim fails if any of the following occurs:

- an equal-budget SFC plus communication-model pipeline matches joint CMPS on
  held-out chemistry and adversarial groups;
- the improvement disappears when placement is fixed, showing that packing
  and causal scheduling were not responsible;
- only hand-designed adversarial examples improve while provenance-reviewed
  persistent workloads tie;
- abstract epoch improvements do not survive compiler resource accounting or
  functional simulator execution; or
- the compact backend cannot preserve at least the frozen memory margin.

In those outcomes, retain the exact formal result if it remains strong, but do
not market the project as a WSE chemistry acceleration paper.
