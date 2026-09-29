# Causal Multicast Packing and Scheduling (CMPS)

Status: formal model for the abstract WaferQEq compiler layer.

This document defines the optimization problem used by the current host IR,
verifier, exhaustive oracle, fixed-tree MILP, and precedence certificates. It
does **not** define physical WSE-3 execution time or prove that a schedule is
legal CSL.

## 1. Scope and terminology

**Causal Multicast Packing and Scheduling (CMPS)** jointly chooses:

1. a directed, adjacent-link multicast tree for every value;
2. which co-traveling values share a batch;
3. the epoch and abstract slot of every batch; and
4. the named abstract sender and receiver resources used by every batch.

The base problem fixes the physical placement represented by `WorkloadIR`.
Injective logical placement is an outer finite optimization layer. The primary
objective implemented today is the number of causal epochs.

An epoch is a barrier. A value received in epoch \(e\) may first be forwarded
in epoch \(e+1\), regardless of its slot. Slots model simultaneous abstract
resource steps within an epoch; they do not permit same-epoch multi-hop
forwarding.

## 2. Input

### 2.1 Mesh

Let \(G=(P,A)\) be the directed version of a rectangular nearest-neighbor
mesh. \(P=\{0,\ldots,n-1\}\) is the row-major PE set. For every undirected
nearest-neighbor mesh edge \(\{p,q\}\), both arcs \((p,q)\) and \((q,p)\)
belong to \(A\).

For the complexity statements below, the mesh is represented explicitly:
the input length counts its \(n\) PEs and \(|A|\) arcs. A succinct grid whose
dimensions encode exponentially many implicit PEs is outside this model.

### 2.2 Multicast demands

Let \(V=\{0,\ldots,m-1\}\) be a set of indivisible values. Each value
\(v\in V\) has:

- a source PE \(s_v\in P\);
- a nonempty terminal set \(T_v\subseteq P\), with \(s_v\in T_v\); and
- a positive integer payload \(w_v\) measured in abstract words.

One copy is initially resident at \(s_v\). Every PE in \(T_v\) must
eventually hold a copy. Additional nonterminal PEs may hold transit copies.
Values cannot be split into fragments.

### 2.3 Hash-bound abstract profile

An abstract profile is

\[
\Phi=(K,B,O,I,M,\mathcal R_S,\mathcal R_R,c),
\]

where:

- \(K\ge 1\) is the number of slots per epoch;
- \(B\ge 1\) is the maximum words in one batch;
- \(O\ge 1\) is the maximum outgoing batches from one PE in one slot;
- \(I\ge 1\) is the maximum incoming batches to one PE in one slot;
- \(M\ge 1\) is the maximum resident payload words on one PE;
- \(\mathcal R_S\) is the set of named abstract sender resources;
- \(\mathcal R_R\) is the set of named abstract receiver resources; and
- \(c(r)\ge 1\) is the per-PE, per-slot capacity of named resource \(r\).

The serialized schedule contains the SHA-256 digest of \(\Phi\). The digest
prevents a schedule from declaring or silently changing the limits against
which it is checked. It does not establish that those limits match a WSE
image.

## 3. Variables and schedule certificate

For a candidate horizon \(H\), a CMPS certificate contains the following
objects.

### 3.1 Multicast-tree variables

For every \(v\in V\), PE \(p\in P\), and arc \(a\in A\):

- \(y_{v,p}\in\{0,1\}\) indicates that \(p\) is a resident or transit node
  for \(v\);
- \(x_{v,a}\in\{0,1\}\) indicates that \(a\) is an edge of the tree for
  \(v\); and
- \(d_{v,p}\in\{0,\ldots,n-1\}\) is a tree-depth witness when
  \(y_{v,p}=1\).

The current IR represents these variables as one `MulticastTree` per value.

### 3.2 Packed-link-step variables

For every arc \(a\in A\), epoch \(e\in\{0,\ldots,H-1\}\), and slot
\(k\in\{0,\ldots,K-1\}\), let

\[
Q_{a,e,k}\subseteq V
\]

be the set of values in the unique batch on that directed link and step.
The empty set means that the link is unused. Define

\[
b_{a,e,k}=\mathbf 1[Q_{a,e,k}\ne\varnothing].
\]

For every nonempty batch, \(\rho^S_{a,e,k}\in\mathcal R_S\) and
\(\rho^R_{a,e,k}\in\mathcal R_R\) select its named sender and receiver
resources.

`TransferBatch` is the concrete current-IR representation of one nonempty
\(Q_{a,e,k}\).

### 3.3 Arrival epochs

Define the arrival epoch \(\alpha_{v,p}\) for every selected tree node:

- \(\alpha_{v,s_v}=-1\);
- for \(p\ne s_v\), \(\alpha_{v,p}\) is the epoch of the unique selected
  incoming tree edge for \(p\).

The value is resident at \(p\) at the start of epoch
\(\alpha_{v,p}+1\).

## 4. Feasibility

### 4.1 Exact rooted adjacent-link arborescences

For every value \(v\):

1. \(y_{v,s_v}=1\) and \(y_{v,p}=1\) for every \(p\in T_v\).
2. The root has no selected incoming edge:

   \[
   \sum_{(q,s_v)\in A}x_{v,(q,s_v)}=0.
   \]

3. Every other selected node has exactly one parent:

   \[
   \sum_{(q,p)\in A}x_{v,(q,p)}=y_{v,p}
   \quad\text{for }p\ne s_v.
   \]

4. A selected edge has selected endpoints.
5. \(d_{v,s_v}=0\), and every selected edge \((p,q)\) satisfies

   \[
   d_{v,q}=d_{v,p}+1.
   \]

The indegree and depth constraints exclude cycles and detached components.
Consequently the selected edges form one directed mesh arborescence rooted at
\(s_v\) and spanning all terminals. The current model permits nonterminal
leaves; deleting one can never destroy feasibility or increase epoch count,
so it is unnecessary in an inclusion-minimal witness.

### 4.2 Every selected value-edge operation occurs exactly once

For every value \(v\) and arc \(a\):

\[
\sum_{e=0}^{H-1}\sum_{k=0}^{K-1}
 \mathbf 1[v\in Q_{a,e,k}]
=x_{v,a}.
\]

This simultaneously prohibits a missing tree operation, duplicate
transmission on one tree edge, and transmission on an edge absent from the
tree.

### 4.3 Indivisible batch capacity

For every link step:

\[
\sum_{v\in Q_{a,e,k}}w_v\le B.
\]

There is at most one batch on a directed link in one slot because
\(Q_{a,e,k}\) is a single set. Opposite link directions are distinct.

### 4.4 Epoch-barrier causality

If \(v\in Q_{(p,q),e,k}\), then \(p\) must hold \(v\) at the start of
epoch \(e\):

\[
e\ge \alpha_{v,p}+1.
\]

For a nonroot sender, this is strict precedence between the incoming parent
operation and every outgoing child operation:

\[
\alpha_{v,p}<e.
\]

Slots do not appear in this inequality. Receiving in an earlier slot of the
same epoch is insufficient.

Because every nonroot tree node has one incoming edge, this rule also means a
PE receives a particular value exactly once.

### 4.5 Per-step link, injection, and acceptance limits

For every PE \(p\), epoch \(e\), and slot \(k\):

\[
\sum_{(p,q)\in A}b_{(p,q),e,k}\le O
\]

and

\[
\sum_{(q,p)\in A}b_{(q,p),e,k}\le I.
\]

Sending and receiving are distinct abstract capacities. A PE may send one
resident value while receiving another in the same slot if all separate
limits permit it.

### 4.6 Named abstract resources

For every PE \(p\), epoch \(e\), slot \(k\), and sender resource
\(r\in\mathcal R_S\):

\[
\sum_{\substack{q:(p,q)\in A\\
                 \rho^S_{(p,q),e,k}=r}}
b_{(p,q),e,k}\le c(r).
\]

For every PE \(p\), epoch \(e\), slot \(k\), and receiver resource
\(r\in\mathcal R_R\):

\[
\sum_{\substack{q:(q,p)\in A\\
                 \rho^R_{(q,p),e,k}=r}}
b_{(q,p),e,k}\le c(r).
\]

The v1 model imposes no value-specific compatibility between a batch and a
resource name.

### 4.7 Persistent resident memory

Residency is monotone and no value is evicted. Therefore it suffices to check
the final selected tree nodes:

\[
\sum_{v\in V} w_v y_{v,p}\le M
\quad\text{for every }p\in P.
\]

This includes source, terminal, and transit copies.

### 4.8 Horizon normalization

If no operation exists, the epoch count is zero. Otherwise:

\[
C=1+\max\{e:b_{a,e,k}=1\}.
\]

Globally empty epochs can be removed and later epochs shifted earlier without
violating strict causal precedence. Thus an optimal certificate may be
normalized to use the contiguous epoch set
\(\{0,\ldots,C-1\}\).

## 5. Objective and decision version

### 5.1 Current primary objective

The implemented abstract optimization objective is:

\[
\operatorname{minimize} C,
\]

the number of occupied causal epochs.

Batch count, payload word-hops, transit residency, descriptor bytes, and
compile time are useful secondary diagnostics. Minimizing any one of them is
not equivalent to minimizing \(C\).

### 5.2 CMPS-DEC

**CMPS-DEC**

- **Instance:** a fixed-placement workload \((G,V,s,T,w)\), an abstract
  profile \(\Phi\), and a nonnegative integer \(H\).
- **Question:** does a feasible CMPS schedule with \(C\le H\) exist?

All integers are encoded in binary unless a restricted source problem states
otherwise.

### 5.3 Future device-cost extension

The paper ultimately requires a calibrated max-plus critical-path objective
including device operations, descriptor handling, task activation, barriers,
and build/upload amortization. That extension is **not** the objective proved
optimal by the current exhaustive oracle or fixed-tree MILP. Abstract epoch
optimality must not be reported as physical-cycle optimality.

## 6. Problem variants and their relation

| Variant | Fixed | Chosen |
|---|---|---|
| J-CMPS | Logical demands and mesh | Injective placement, trees, batches, schedule |
| CMPS | Physical placement | Trees, batches, schedule |
| FT-CMPS | Physical placement and trees | Batches and schedule |
| FB-CMPS | Physical placement, trees, and batch membership/link | Epochs, slots, resources |
| Verification | Complete `ScheduleIR` and profile | Nothing |

For one placed workload \(I\), fixed trees \(E\), fixed batch grouping \(Q\),
and feasible concrete schedule \(S\):

\[
\operatorname{OPT}_{\mathrm{CMPS}}(I)
\le
\operatorname{OPT}_{\mathrm{FT}}(I,E)
\le
\operatorname{OPT}_{\mathrm{FB}}(I,E,Q)
\le
C(S).
\]

An infeasible restricted variant has value \(+\infty\).

For a logical problem with permitted injective placements \(\Pi\):

\[
\operatorname{OPT}_{\mathrm{J}}=
\min_{\pi\in\Pi}
\operatorname{OPT}_{\mathrm{CMPS}}(I_\pi).
\]

The current placement oracle computes this outer minimum by enumeration. It
does not model colocation, compute load, migration cost, or a placement change
over time.

## 7. Complexity

### Theorem 1

CMPS-DEC is strongly NP-complete, even under all of the following
restrictions:

- the mesh is one \(2\times1\) link;
- physical placement is fixed;
- every multicast tree is fixed and consists of that one directed link;
- every value is initially ready at the same source;
- there is one slot per epoch;
- there is one sender and one receiver resource, each with capacity one; and
- resident memory is nonbinding.

Equivalently, FT-CMPS is strongly NP-complete on a one-link mesh. The
optimization form is strongly NP-hard.

### Proof: strong NP-hardness

Reduce from **3-PARTITION**. An instance contains \(3m\) positive integers
\(a_1,\ldots,a_{3m}\) and a target \(B_3\) such that

\[
\sum_i a_i=mB_3
\quad\text{and}\quad
\frac{B_3}{4}<a_i<\frac{B_3}{2}.
\]

The question is whether the integers can be partitioned into \(m\) triples,
each summing to \(B_3\). 3-PARTITION remains NP-complete when its numbers are
polynomially bounded, so it is strongly NP-complete.

Construct two adjacent PEs \(p_0,p_1\). For every integer \(a_i\), create one
value \(v_i\) with:

\[
s_{v_i}=p_0,\qquad
T_{v_i}=\{p_0,p_1\},\qquad
w_{v_i}=a_i.
\]

Its fixed tree is the single arc \((p_0,p_1)\). Set the profile to:

- \(K=1\);
- maximum batch words \(B=B_3\);
- \(O=I=1\);
- one sender resource and one receiver resource, each of capacity one; and
- \(M=mB_3\).

Set the decision horizon to \(H=m\).

If the 3-PARTITION instance is feasible, transmit each triple as one packed
batch in one of \(m\) epochs. Every batch has exactly \(B_3\) words, so the
CMPS instance is feasible.

Conversely, suppose a CMPS schedule uses at most \(m\) epochs. One slot and
one directed link permit at most one batch per epoch, and each batch contains
at most \(B_3\) words. The schedule must transmit all \(mB_3\) words exactly
once. It therefore uses exactly \(m\) full batches. Since every item is
strictly greater than \(B_3/4\), no batch contains four items. Since every
item is strictly less than \(B_3/2\), two items cannot fill a batch. Thus every
full batch contains exactly three items summing to \(B_3\), which is a valid
3-partition.

The construction has linear combinatorial size and introduces only
polynomially bounded arithmetic derived from the strongly restricted
3-PARTITION instance. It is therefore a strong reduction. \(\square\)

### Proof: membership in NP

A certificate consists of an optional placement, at most \(n-1\) tree edges
per value, one batch membership for every selected value-edge operation, and
polynomial-size epoch, slot, and resource labels.

There are at most \(m(n-1)\) value-edge operations. Every nonempty batch
contains at least one operation, and a normalized epoch contains at least one
batch. Hence certificate size is polynomial even when \(H\) is encoded in
binary.

Arborescences, operation uniqueness, integer payload sums, causal order,
link/PE/resource capacities, memory, and the horizon can all be checked in
polynomial time. Therefore CMPS-DEC belongs to NP. Combined with the
reduction, it is strongly NP-complete. \(\square\)

## 8. Red-team of the reduction

The reduction depends on the following explicit model properties:

1. **No alternate route:** the mesh has only two PEs, and the fixed tree is
   the sole source-to-terminal arc.
2. **No item splitting:** one value is indivisible and its selected edge is
   scheduled exactly once.
3. **No dropped or duplicate items:** every fixed tree edge must occur exactly
   once.
4. **No second batch in an epoch:** there is one slot, one directed link, and
   unit link/resource capacity.
5. **No causal complication:** all values are resident at \(p_0\) before
   epoch zero.
6. **No memory obstruction:** both PEs can hold all \(mB_3\) words.
7. **'At most \(m\)' is sufficient:** total payload equals total capacity of
   \(m\) epochs, forcing exactly \(m\) full batches.
8. **Triples are forced:** the strict 3-PARTITION size inequalities exclude
   both four-item batches and full two-item batches.
9. **Strongness is preserved:** neither the mesh nor the schedule horizon is
   expanded pseudo-polynomially in \(B_3\).

The proof does **not** establish hardness when batch membership is also fixed.
Calling FB-CMPS strongly NP-hard would require a separate scheduling
reduction.

## 9. Tractable and exactly solvable special cases

These cases delimit the source of hardness; they are not claims about the
general problem.

### 9.1 Complete-schedule verification

When placement, trees, batches, epochs, slots, and resource labels are fixed,
verification is polynomial. This is the role of the current independent
verifier.

### 9.2 One value with nonbinding step resources

Suppose there is one value, its payload fits one batch, memory is feasible,
and per-step link, sender, receiver, and named-resource limits are sufficient
to execute every edge at a common tree depth simultaneously. For a fixed
tree, the optimum is its maximum root-to-node depth: schedule every depth-\(d\)
edge in epoch \(d-1\).

If the tree is variable and the same nonbinding assumptions hold, a mesh BFS
tree spanning the terminals attains

\[
\max_{t\in T_v}\operatorname{dist}_G(s_v,t),
\]

which is also a dilation lower bound.

### 9.3 One link with equal payloads

For \(q\) values of common payload \(w\) on one link, one slot per epoch, and
batch capacity \(B\), let \(k=\lfloor B/w\rfloor\). If \(k\ge1\), the optimum
is \(\lceil q/k\rceil\). Variable item sizes turn this same topology into the
strongly NP-complete special case above.

### 9.4 Fixed-batch precedence without resource conflicts

Fix every tree and batch grouping. Create a DAG whose vertices are batches.
Add an edge \(A\to B\) whenever a value traverses consecutive tree edges in
batches \(A\) and \(B\). If all link, slot, sender, receiver, and named-resource
conflicts are ignored or guaranteed nonbinding, the minimum causal epochs is
the DAG's longest path in vertices.

With resource conflicts, the longest path remains a valid lower bound but need
not be attainable. If a verifier-accepted schedule has the same epoch count
as this lower bound, it proves the optimum for that fixed grouping.

### 9.5 Fixed parameter sizes

For constant \(n\) and \(m\), finite enumeration of residency states, first
deliveries, packings, and slots is polynomial in the remaining input
bit-length. There are at most \(m(n-1)\) nonempty batches, and symmetric used
slot labels can be compressed to an initial range of at most that size, so a
large binary-encoded \(K\) does not require enumeration of empty slots. The
current oracle uses fixed small sizes operationally for at most eight PEs and
eight values; its worst-case exponential dependence remains material.

## 10. Packing-induced precedence counterexample

Packing fewer batches can increase the causal critical path.

Consider the line

\[
0\longrightarrow1\longrightarrow2\longrightarrow3
\]

with one slot per epoch, unit sender/receiver capacities, separate send and
receive resources, batch capacity two, payloads \(w_0=w_1=1\), and sufficient
memory.

- Value \(v_0\) starts at PE 0, has \(T_0=\{0,2\}\), and uses tree edges
  \((0,1),(1,2)\).
- Value \(v_1\) starts at PE 1, has \(T_1=\{1,3\}\), and uses tree edges
  \((1,2),(2,3)\).

Without packing the shared-link operations together, a two-epoch schedule is:

| Epoch | Batches |
|---|---|
| 0 | \(0\to1:\{v_0\}\), \(1\to2:\{v_1\}\) |
| 1 | \(1\to2:\{v_0\}\), \(2\to3:\{v_1\}\) |

Simultaneous send and receive at PE 1 or PE 2 is legal because those resources
are separate.

Now fix the lower-batch-count grouping:

\[
0\to1:\{v_0\},\qquad
1\to2:\{v_0,v_1\},\qquad
2\to3:\{v_1\}.
\]

The packed middle batch must wait for \(v_0\) to arrive at PE 1. The first
batch therefore precedes the packed batch through \(v_0\), while the packed
batch precedes the last batch through \(v_1\). The batch DAG is a three-vertex
chain, so the grouping requires three epochs.

Thus:

- both trees have dilation two;
- packing reduces batch count from four to three; but
- the fixed packed grouping increases causal epochs from two to three.

This does not say packing is always harmful. It shows why 'route, minimize
batches, then schedule' is not equivalent to CMPS. Packing and scheduling must
be decided together. The current test fixture
`packing-couples-two-short-chains` implements this exact example.

### Theorem 2: unbounded separation for batch-count-first packing

For every integer \(r\ge2\), there is an FT-CMPS instance for which every
minimum-batch grouping requires \(r+1\) causal epochs, while joint FT-CMPS
has optimum two. Therefore minimizing batch count before scheduling has
unbounded approximation ratio for the CMPS epoch objective.

#### Proof

Use the directed line of \(r+2\) PEs

\[
p_0\longrightarrow p_1\longrightarrow\cdots\longrightarrow p_{r+1}
\]

and \(r\) unit-payload values \(v_0,\ldots,v_{r-1}\). Value \(v_i\) has
source \(p_i\), terminal set \(\{p_i,p_{i+2}\}\), and the fixed two-edge
tree

\[
(p_i,p_{i+1}),\ (p_{i+1},p_{i+2}).
\]

Use one slot, batch capacity two, one outgoing and one incoming batch per PE
and slot, separate unit-capacity sender and receiver resources, and resident
memory three.

Let \(L_j=(p_j,p_{j+1})\). Link \(L_0\) carries only the first operation of
\(v_0\), link \(L_r\) carries only the second operation of \(v_{r-1}\), and
every internal link \(L_j\), \(1\le j\le r-1\), carries exactly two
operations: the second operation of \(v_{j-1}\) and the first operation of
\(v_j\).

Every used link needs at least one batch, so any grouping needs at least
\(r+1\) batches. Packing the two unit operations on every internal link
attains that lower bound. Consequently every minimum-batch grouping has one
batch \(B_j\) on each \(L_j\). For every value \(v_i\), its first operation
is in \(B_i\) and its second is in \(B_{i+1}\). Epoch-barrier causality hence
forces

\[
B_0\to B_1\to\cdots\to B_r.
\]

The grouping requires at least \(r+1\) epochs, and scheduling \(B_j\) in
epoch \(j\) attains that bound.

Joint FT-CMPS instead sends every first tree edge as a singleton batch in
epoch zero and every second tree edge as a singleton batch in epoch one.
Each directed link is used once per epoch. At an internal PE, a simultaneous
send and receive use the separate abstract resources, so all profile limits
hold. Resident memory three is sufficient. The tree-depth lower bound is two,
so this schedule is optimal. The ratio is \((r+1)/2\), which is unbounded.
\(\square\)

This theorem is a CMPS-specific separation, not a claim that precedence-aware
batching is new. Cheng, Yuan, and Yang study parallel-batch-machine scheduling
with precedence constraints, release dates, and capacity
(<https://doi.org/10.1016/j.cor.2003.09.001>), and Sun et al. formulate precedence-safe compatible
batch selection through weighted clique partitioning and contracted-DAG
acyclicity for series-parallel FPGA task graphs
(<https://arxiv.org/abs/2606.31481>). The distinguishing structure here is a
mesh of concurrently active directed links, multi-hop value readiness,
variable-payload co-packing, and per-link/per-PE resource constraints while
trees may also be selected. The scalable evaluation must compare against a
strong adaptation of that precedence-aware batching approach.

The theorem applies to a static maximum-compatible packer that groups every
payload-fitting pair on a common link without considering arrival epochs. It
does not claim a separation from a precedence-aware packing heuristic; such a
heuristic is already moving toward joint CMPS. The four-PE counterexample is
the \(r=2\) member of this family.

`tests/test_cmps_separation_family.py` constructs and independently verifies
both schedules, the fixed-tree lower bound, and the packed precedence chain
for \(r=2,\ldots,8\). The finite replay guards the implementation/example
correspondence; the proof above establishes the asymptotic statement.

### Theorem 3: exact aligned-tree pipelining

The unbounded separation above requires values with staggered sources and
therefore different readiness on their overlapping tree edges. In the
opposite, fully aligned and edge-uncoupled restriction, packing first is
exactly optimal.

Let \(V\) be a finite nonempty set of values. Let \(T\) be one fixed directed
adjacent-link tree rooted at \(s\), with depth \(D\ge 1\). Let \(B>0\), and
let \(K\ge1\) be an integer. The theorem has exactly the following
hypotheses:

- **AT1 (aligned release and route):** every value is resident at \(s\)
  before epoch 0 and traverses every edge of exactly \(T\), exactly once;
- **AT2 (indivisible capacity packing):** each payload \(w_i\) is finite and
  satisfies \(0<w_i\le B\), values cannot be split, and \(P^\star\) is the
  minimum number of capacity-\(B\) bins that partition \(V\);
- **AT3 (uniform edge service):** every directed edge has batch capacity
  \(B\) and \(K\) edge-local slots per epoch, with at most one batch on that
  edge in one slot; and
- **AT4 (strict epoch barrier):** a value received in epoch \(e\) may be
  forwarded no earlier than epoch \(e+1\).

This is an intentionally restricted domain with **no coupling across
distinct directed edges**. In particular, fanout limits, endpoint
injection/acceptance limits, named sender/receiver resources, resident-memory
limits, release dates, and every other cross-edge or cross-value constraint
are absent or nonbinding. Slot labels are edge-local: an incoming edge and
any number of outgoing edges may independently use the same slot, and
distinct outgoing edges do not consume a shared budget. These exclusions are
part of the theorem, not consequences of it.

Here \(P^\star\) counts batches on any one tree edge; it is neither a word
volume nor an epoch count. With the degenerate cases shown explicitly, the
extended optimum is

\[
\operatorname{OPT}_{\mathrm{FT}}(V,T)=
\begin{cases}
0, & V=\varnothing\ \text{or}\ D=0,\\[3pt]
\left\lceil P^\star/K\right\rceil+D-1,
   & V\ne\varnothing\ \text{and}\ D\ge1\ \text{under AT1--AT4}.
\end{cases}
\]

The first branch is a zero-transmission convention outside the
nondegenerate theorem and outside every approximation-ratio statement below.
For the second branch, an optimum is obtained by reusing one optimal bin
partition on every edge and pipelining the bins by tree depth.

#### Proof: lower bound

Choose a root-to-node path of depth \(D\), and let \(a_0\) be its first
edge. Every value uses \(a_0\), because every fixed value tree is exactly
\(T\). Indivisibility and the exactly-once value-edge rule make the batches
scheduled on \(a_0\) a partition of all values into capacity-\(B\) bins, so
there are at least \(P^\star\) such batches.

One directed link can carry at most one batch in each of the \(K\) link slots
of an epoch, so it can discharge at most \(K\) of those \(P^\star\) batches
per epoch. Consequently, the last batch on \(a_0\) occurs no earlier than
epoch

\[
e_0=
\left\lceil\frac{P^\star}{K}\right\rceil-1.
\]

Take any value in that nonempty last batch. It must still traverse the
remaining \(D-1\) edges of the selected depth-\(D\) path. Strict
epoch-barrier causality advances each consecutive edge by at least one
epoch, so the final edge occurs no earlier than epoch \(e_0+D-1\). The
occupied epoch count is therefore at least

\[
e_0+D
=
\left\lceil\frac{P^\star}{K}\right\rceil+D-1.
\]

#### Proof: matching construction

Fix an optimal bin partition
\(C_0,\ldots,C_{P^\star-1}\). For bin \(C_i\), define

\[
g_i=\left\lfloor\frac{i}{K}\right\rfloor,
\qquad
k_i=i\bmod K.
\]

For every tree edge whose sender has tree depth \(h\), schedule one batch
containing \(C_i\) in epoch \(g_i+h\) and slot \(k_i\). Consecutive index
groups contain at most \(K\) bins, so every edge sends at most \(K\) bins in
an epoch and no edge repeats a slot in that epoch.

Every batch respects capacity by construction. A depth-zero send uses values
resident before epoch 0. For \(h\ge1\), the depth-\(h\) send of \(C_i\)
occurs in the epoch after its depth-\(h-1\) receive, so AT4 holds. Replicating
the same bin onto several child edges, and receiving on one edge while
sending on another, is legal precisely because AT3 is edge-local and the
restricted domain has no cross-edge coupling.

The last used epoch is

\[
\left(\left\lceil\frac{P^\star}{K}\right\rceil-1\right)+(D-1),
\]

so this schedule occupies exactly
\(\lceil P^\star/K\rceil+D-1\) epochs and meets the lower bound.
\(\square\)

#### Corollary 3.1: equal payloads

For \(V\ne\varnothing\) and \(D\ge1\), if every value has payload \(w\), let
\(q=\lfloor B/w\rfloor\). Then

\[
P^\star=\left\lceil\frac{m}{q}\right\rceil
\]

and the optimum has the closed form

\[
\left\lceil
\frac{\lceil m/q\rceil}{K}
\right\rceil+D-1.
\]

Thus this aligned equal-payload restriction is exactly solvable by a
deterministic linear pass plus schedule emission.

#### Corollary 3.2: a direct two-approximation

For heterogeneous payloads with \(m=|V|>0\) and \(D\ge1\), run deterministic
Next Fit in any fixed value order and reuse its bins on every tree edge. If
Next Fit emits \(P_{\rm NF}\) bins, the load of every bin plus the following
bin is greater than \(B\). Pairing consecutive bins gives the standard bound

\[
P_{\rm NF}\le 2P^\star-1.
\]

Therefore its pipeline length \(C_{\rm NF}\) satisfies

\[
C_{\rm NF}
\le
\left\lceil\frac{2P^\star-1}{K}\right\rceil+D-1
\le
2\left\lceil\frac{P^\star}{K}\right\rceil+D-1
=
2\operatorname{OPT}_{\mathrm{FT}}-(D-1)
\le
2\operatorname{OPT}_{\mathrm{FT}}.
\]

This is a self-contained worst-case bound, not a claim that Next Fit
or bin-packing approximation is new. No approximation ratio is asserted when
\(\operatorname{OPT}_{\mathrm{FT}}=0\).

#### Structural interpretation and claim boundary

Theorems 2 and 3 identify one precise model boundary:

- with one common source, one common tree, identical readiness, and
  edge-independent service, a consistent pack-then-pipeline decomposition is
  exact; but
- shifting the sources by one hop makes minimum-batch packing merge otherwise
  parallel causal chains and produces the unbounded gap.

This is an exact tractable CMPS anchor and a sanity theorem for the model. It
does not prove that arbitrary equal-source instances, partially shared trees,
or precedence-aware decompositions are easy. Different trees can invalidate
the deepest-first-edge lower bound, while fanout, endpoint, named-resource,
memory, and release constraints can invalidate the construction. No
literature-first or novelty claim is attached to the theorem.

The congestion-plus-dilation shape of the formula is related in form to the
store-and-forward packet-routing line of Leighton--Maggs--Rao and to
Rothvoß, *A simpler proof for \(O(\text{congestion}+\text{dilation})\) packet
routing* (<https://arxiv.org/abs/1206.3718>). We do not claim equivalence:
the restricted CMPS object includes multicast duplication and indivisible
bin packing, while deliberately removing the cross-edge contention central
to general packet routing.

Chou et al., *Precedence-Constrained Arborescences*
(<https://arxiv.org/abs/2208.02327>), optimize arborescence selection under a
different precedence model. Here the common arborescence is supplied and
fixed, and the schedule packs several values before transmitting them. This
is only a conservative scope distinction; it is not a claim of priority,
equivalence, incomparability, or a consequence in either direction.

`tests/test_cmps_aligned_tree_pipeline.py` independently computes the small
fixture bin optima, constructs and verifies heterogeneous and equal-payload
pipelines on a branching tree, checks the per-edge/epoch slot construction,
and cross-checks \(K=1,2,3\) against the fixed-tree MILP. It also tests the
empty and depth-zero conventions, rejects invalid formula inputs, mutates a
schedule to expose the strict epoch barrier, and supplies explicit
different-tree and cross-edge-fanout boundary counterexamples.

The prospective falsification sweep is:

1. enumerate rooted mesh arborescences through six PEs, payload vectors
   through six values, \(K\in\{1,2,3\}\), and small capacities, explicitly
   including \(K\mid P^\star\), \(K\nmid P^\star\), and \(K>P^\star\);
2. compute \(P^\star\) with an independent subset dynamic program;
3. compare the formula with the fixed-tree MILP whenever its run completes
   normally; and
4. separately mutate common source and common tree and add fanout,
   named-resource, memory, and release coupling to locate minimal boundary
   counterexamples.

The checked tests include nondivisible and excess-slot cases and compare
\(K=1,2,3\) against the fixed-tree MILP. Replacing
\(\lceil P^\star/K\rceil\) by floor division, by \(P^\star\), or by a word
volume would fail this matrix. Any verifier-accepted, assumption-preserving
instance whose numerical fixed-tree optimum differs from the formula requires
withdrawing or correcting Theorem 3. A numerical agreement sweep supports
implementation correspondence; the proof above, not the MILP, establishes
the theorem.

## 11. Claims supported by current code

| Component | Supported claim | Explicit limitation |
|---|---|---|
| Canonical IR and codecs | Workload, schedule, and abstract profile are deterministic and content-addressable | They are v1 abstract objects, not a CSL image contract |
| `verify_multicast_trees` | Exact adjacent-link rooted arborescences are independently checked | It does not choose or optimize trees |
| `verify_schedule` | Tree operations, epoch causality, packing, slots, named abstract resources, and resident words are replayed | It checks only the supplied abstract profile |
| `bounds.py` | Exact-integer topology/profile lower bounds and fixed-tree diagnostics are computed | They are not cycle predictions and are not collectively complete |
| `synthesize_exact_schedule` | On a completed run with at most eight PEs and eight values, BFS proves the minimum CMPS epoch count for one fixed placement, including variable trees, transit nodes, packing, and scheduling | Hitting a state/action cap raises `OracleSearchLimit` and yields no claim; the frontier digest is not a standalone proof |
| `synthesize_exact_placement_schedule` | Every permitted injective placement is enumerated and the best completed fixed-placement optimum is selected | It has no colocation, compute, migration, or time-varying placement model |
| `solve_fixed_tree_milp` | For supplied trees and a verified incumbent horizon, SciPy/HiGHS returns a zero-gap numerical FT-CMPS optimum whose rounded binary witness is replayed against exact integer rows and the independent verifier | `formal_proof=False`; solver branch-and-bound optimality is numerical, and the model does not choose trees |
| Exhaustive/MILP differential tests | The two methods agree on the epoch optimum for the tested oracle-selected fixed trees | This is not a second independent implementation of full variable-tree CMPS |
| Fixed-batch precedence certificate | The complete direct causal batch DAG and a canonical longest path are digest-bound and independently rebuilt | It is a causal lower bound when resource conflicts remain; it does not optimize trees, packing, or resources |
| Aligned-tree theorem fixtures | Consistent optimal bins pipelined by tree depth attain the proved exact FT-CMPS formula on the checked branching cases | This covers one common source and one common fixed tree with nonbinding fanout and memory; it is not a general decomposition guarantee or a literature-novelty claim |

An exhaustive-oracle result proves optimality only if the search returns
normally. A deterministic search-summary hash supports reproducibility but
does not allow a checker to infer that all actions were enumerated without
rerunning the search implementation.

The fixed-tree MILP record proves exact feasibility of the rounded witness
against the encoded integer rows. Its no-better-solution claim still relies
on the numerical HiGHS zero-gap branch-and-bound result and exact agreement of
the reported primal and dual values with the integer witness objective. It is
therefore a numerical solver certificate, not a proof-assistant or
independently checkable branch-and-bound proof.

The fixed-batch precedence certificate is exact for precedence. It proves the
full fixed-grouping epoch optimum only when paired with a feasible schedule
whose epoch count meets the certified longest-path lower bound.

## 12. Current M4 interpretation

For the frozen M4 grouping, the fixed-tree dilation is 19, the grouping has a
20-batch causal path, and its schedule realizes 20 epochs. Therefore 20 remains
exact for that grouping.

The fixed-tree repacking question is also resolved. A different schedule with
the same workload, placement, trees, abstract profile, and 6,288 value-edge
events independently verifies with 19 epochs and 1,406 batches, versus 2,017
batches in the frozen grouping. Its fixed-batch precedence path is 19. Since
the independently computed fixed-tree dilation lower bound is also 19, the
schedule proves the epoch optimum only. The exact objective does not minimize
batches, so 1,406 is an epoch-optimal witness count, not a batch optimum.
repacked schedule attains the FT-CMPS optimum under the abstract profile.

The time-expanded HiGHS model additionally returned primal and dual objective
19 with zero gap. Its 160,541-variable rounded witness passed exact integer-row
replay. This numerical solver result corroborates the lower-bound-plus-witness
argument; it is not labeled a formal branch-and-bound proof.

Pinned evidence includes:

- model SHA-256 `fcdcd3d8dbe371dd072ffed3409612e3303117b39634b19deb2aca9e4f685251`;
- witness SHA-256 `ba363cb1e8c95ad4c47e9c5cd7d3ecb7dfced01b31b39a11905b2d10483ef9b1`;
- schedule SHA-256 `3a65dc903ec2aad0ee812753bf85d8033fdc3512d5c68af614ed65892f01ca2d`;
  and
- precedence-certificate SHA-256
  `b30c40cfe54f9fb2e9ddb5672a85ee7254d0eac9aca9a30c2395e47b6344c921`.

This establishes that the earlier 20 epochs were a packing/scheduling artifact
for the fixed trees. It does **not** prove that the trees are globally optimal,
that either representation is CSL legal, that epochs predict simulator or
physical cycles, or that M4 is scalable.

## 13. Abstract-profile and WSE claim boundary

The current verifier deliberately leaves the following device properties
unverified:

- active and envelope masks;
- buffers and pending receives;
- colors and router configuration;
- descriptor and local-memory bytes;
- DSRs and microthreads;
- packing lanes and terminal deposition slots;
- queues and task IDs; and
- storage allocation and liveness.

Named resources such as `sender:send0` are abstract counters. Giving them
WSE-like names does not bind them to a compiled image.

Accordingly, the strongest current wording is:

> 'CMPS synthesizes and verifies minimum-epoch schedules under a hash-bound
> abstract link/slot profile.'

The following wording is not yet supported:

- 'CSL-legal schedule';
- 'WSE-executable schedule';
- 'WSE cycle optimum';
- 'WSE-3 speedup'; or
- 'physical critical path.'

Those claims require IR v2, a pinned image/resource profile, generic CSL
lowering, compile and functional simulator conformance, and, where physical
performance is claimed, WSE-3 measurements.

## 14. Claims that must be weakened

1. **Hardness scope:** claim strong NP-completeness for CMPS and FT-CMPS, not
   for fixed-batch scheduling. The 3-PARTITION proof needs variable packing.
2. **Independent exactness:** current exhaustive/MILP agreement independently
   cross-checks fixed-tree packing and scheduling on oracle-selected trees; it
   does not independently cross-check full tree selection.
3. **MILP certificate:** call it a zero-gap numerical MILP result with exact
   witness replay, not a formal optimality proof.
4. **Precedence certificate:** call it an exact fixed-batch causal lower bound.
   It proves a full fixed-grouping optimum only when a feasible schedule meets
   it.
5. **Placement:** call current placement optimization exhaustive injective
   outer enumeration, not a device-aware joint placement model.
6. **M4:** say its fixed grouping requires 20 epochs; do not say its fixed
   trees or workload require 20 until repacking/tree optimization resolves
   that question.
7. **Objective:** say minimum abstract causal epochs, not minimum cycles or
   minimum critical-path time.
8. **WSE scope:** use 'abstract multicast optimizer' until every relevant
   backend resource is represented and compile/simulator conformance passes.
