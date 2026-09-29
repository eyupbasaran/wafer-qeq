# Experiment 017 Square Strict-Pair Theorem, Version 1

Date: 2026-07-27

Status: structural theorem and bounded production verification record; not a
Fabric Simulator, chemistry-performance, or WSE-3 hardware result.

## Claim boundary

This document proves an infinite family in a restricted four-state abstract
routing-and-batching model. The four states contain exactly one registered YX
incumbent and one registered XY alternative for each of two values.

The current production generator and exact optimizer have been checked only for

\[
m\in\{1,2,3\},\qquad p\in\{1,2\}.
\]

Those finite checks do not prove that the production candidate portfolio has
the same endpoints for every \(m\) or \(p\). In particular, at capacity \(p\),
production congestion candidates appear and make the full-portfolio endpoint
scale-specific. The all-\(m\) result below therefore applies to the restricted
four-state neighborhood, not automatically to every candidate emitted by the
production generator.

The following remain unverified:

- executable local-plus-transit merging of two source-distinct values;
- Fabric Simulator packetization, counters, cycles, or throughput;
- prevalence or benefit in chemistry-derived QEq traffic;
- execution or performance on physical WSE-3 hardware.

## Construction

Fix integers \(m\geq 1\) and payload size \(p\geq 1\). Use the square mesh

\[
V_m=\{0,\ldots,2m\}^2
\]

with unit nearest-neighbor directed links. Let

\[
t=(0,0),\qquad s_0=(m,m),\qquad s_1=(2m,m).
\]

Both values have the common consumer \(t\), but their sources are distinct.
For each value, register a YX incumbent \(I\) and an XY alternative \(A\):

\[
\begin{aligned}
I_0 &: (m,m)\downarrow(m,0)\leftarrow(0,0),\\
A_0 &: (m,m)\leftarrow(0,m)\downarrow(0,0),\\
I_1 &: (2m,m)\downarrow(2m,0)\leftarrow(0,0),\\
A_1 &: (2m,m)\leftarrow(0,m)\downarrow(0,0).
\end{aligned}
\]

Each displayed segment denotes its complete expansion into unit mesh edges.
The state order used throughout is

\[
(II,AI,IA,AA),
\]

where the first letter selects the route of value 0 and the second selects the
route of value 1.

For a state \(X\), define the lexicographic abstract objective

\[
O_C(X)=(E_C(X),B_C(X),L_C(X),H(X),T(X)),
\]

where \(C\) is batch capacity, \(E\) is occupied epochs, \(B\) is launched
directed-edge batches, \(L\) is maximum batches on any directed link, \(H\) is
payload word-hops, and \(T\) is transit-resident words.

The theorem assumes the registered abstract batching semantics:

- a batch traverses at most one mesh edge per epoch;
- a PE may retain a value while waiting for another value;
- values with the same remaining route and consumer may co-pack when their
  combined payload fits;
- \(T\) counts payload-word occurrences at nonterminal path vertices;
- merge PEs have resident capacity for at least \(2p\) payload words, in
  addition to any implementation overhead omitted from this abstraction.

## Theorem

For every integer \(m\geq 1\), the construction above has the following
properties in the restricted four-state model.

1. All four routes are legal, simple, monotone Manhattan-shortest paths.
   The two routes for value 0 both have \(2m\) hops, and the two routes for
   value 1 both have \(3m\) hops.

2. The directed cross-value shared-edge counts are

   \[
   (k_{II},k_{AI},k_{IA},k_{AA})=(m,0,0,2m).
   \]

3. At capacity \(C=2p\),

   \[
   \begin{aligned}
   O_{2p}(II)&=(3m,4m,1,5mp,p(5m-2)),\\
   O_{2p}(AI)&=(3m,5m,1,5mp,p(5m-2)),\\
   O_{2p}(IA)&=(3m,5m,1,5mp,p(5m-2)),\\
   O_{2p}(AA)&=(3m,3m,1,5mp,p(5m-2)).
   \end{aligned}
   \]

4. At capacity \(C=p\),

   \[
   \begin{aligned}
   O_p(II)&=(3m,5m,2,5mp,p(5m-2)),\\
   O_p(AI)&=(3m,5m,1,5mp,p(5m-2)),\\
   O_p(IA)&=(3m,5m,1,5mp,p(5m-2)),\\
   O_p(AA)&=(3m,5m,2,5mp,p(5m-2)).
   \end{aligned}
   \]

Consequently, at capacity \(2p\),

\[
O_{2p}(AA)<O_{2p}(II)<O_{2p}(AI)=O_{2p}(IA).
\]

Thus \(II\) is a strict one-coordinate local minimum, while \(AA\) is the
unique minimum of the registered four-state neighborhood. A
strict-improvement one-coordinate search initialized at \(II\) cannot move,
whereas a search admitting a two-coordinate move can select \(AA\).

At capacity \(p\),

\[
O_p(AI)=O_p(IA)<O_p(II)=O_p(AA).
\]

The essential-pair advantage disappears: a one-coordinate move already reaches
a mixed-state minimum.

## Proof

### Route legality and equal hops

Every unit step decreases either \(x\) or \(y\), remains inside \(V_m\), and
advances toward \(t\). The paths are therefore simple and monotone. The source
distances are

\[
d(s_0,t)=2m,\qquad d(s_1,t)=3m.
\]

Each registered route attains its source's Manhattan distance, proving both
legality and the per-value equal-hop property. Every state consequently has
\(2m+3m=5m\) role-edge incidences.

### Directed overlap

The incumbents share exactly the bottom suffix from \((m,0)\) to \(t\), which
contains \(m\) directed edges.

The two mixed states share no directed edge. In state \(IA\), \(A_1\) passes
through the vertex \(s_0\), from which \(I_0\) departs vertically, but the two
paths still share no edge.

Finally, \(A_0\) is the complete suffix of \(A_1\) from \(s_0\) to \(t\).
That suffix contains \(2m\) directed edges. This proves the overlap signature
\((m,0,0,2m)\).

### Batch and maximum-link counts

At capacity \(2p\), two values on a shared edge fit in one batch. A state with
\(k\) shared directed edges therefore uses

\[
B_{2p}=5m-k
\]

batches. Substituting the overlap signature gives

\[
(B_{II},B_{AI},B_{IA},B_{AA})=(4m,5m,5m,3m).
\]

Every used edge carries one batch, so \(L_{2p}=1\) in all states.

At capacity \(p\), each \(p\)-word value fills a batch by itself. There is one
batch for every role-edge incidence, hence \(B_p=5m\) in all states. Shared
edges carry two batches in \(II\) and \(AA\), while every edge in a mixed state
carries one. Therefore

\[
(L_p(II),L_p(AI),L_p(IA),L_p(AA))=(2,1,1,2).
\]

### Word-hop and transit scaling

The state-invariant word-hop count is

\[
H=p(2m+3m)=5mp.
\]

A path of length \(\ell\) has \(\ell-1\) nonterminal internal vertex
occurrences. Because transit residency counts words per value, including both
values separately when they use the same vertex,

\[
T=p[(2m-1)+(3m-1)]=p(5m-2).
\]

For \(m=p=1\), these formulas reduce to the verified base values \(H=5\) and
\(T=3\).

### Constructive epoch schedules

Every state contains a \(3m\)-hop route for value 1, so \(E\geq 3m\).
The following schedules attain that lower bound.

- In \(AI\) and \(IA\), launch both values immediately along edge-disjoint
  routes. Value 0 finishes at epoch \(2m\), and value 1 finishes at epoch
  \(3m\).
- In \(II\) at capacity \(2p\), launch both immediately. Value 0 reaches
  \(q_I=(m,0)\) at epoch \(m\) and waits. Value 1 reaches \(q_I\) at epoch
  \(2m\). Co-pack the values and traverse the common \(m\)-edge suffix,
  finishing at epoch \(3m\).
- In \(AA\) at capacity \(2p\), retain value 0 at \(s_0\). Value 1 reaches
  \(s_0\) after its first \(m\) hops. Co-pack there and traverse the common
  \(2m\)-edge suffix, finishing at epoch \(3m\).
- In \(II\) at capacity \(p\), value 0 traverses the common suffix first and
  finishes at epoch \(2m\). Value 1 reaches \(q_I\) at epoch \(2m\), follows
  the same suffix in separate batches, and finishes at epoch \(3m\).
- In \(AA\) at capacity \(p\), launch both immediately. Value 0 remains \(m\)
  hops ahead on the shared suffix and finishes at epoch \(2m\); value 1
  finishes at epoch \(3m\).

Thus \(E=3m\) in every state at both capacities. Combining this fact with the
batch, link, word-hop, and transit calculations proves the objective tuples and
their lexicographic ordering.

## Restricted theorem versus production verification

The theorem quantifies over every \(m\geq 1\), but its optimization conclusion
is explicitly restricted to the four registered states. It does not assert
that the production generator emits only these candidates.

Current repository verification is finite:

- exact production checks cover \(m=1,2,3\);
- payload checks cover \(p=1,2\);
- the production YX incumbents and XY alternatives reproduce the intended
  square construction over that bounded set;
- the bounded receipts support the registered-state theorem instances, not an
  all-\(m\) production claim.

At capacity \(p\), production congestion candidates can enter the portfolio as
scale changes. Consequently, the full production optimizer's selected
mixed-state endpoint must be recorded separately for each checked \((m,p)\).
The abstract equality \(O_p(AI)=O_p(IA)\) does not authorize extrapolating one
canonical endpoint across all scales.

An all-\(m\) production theorem would additionally require proof that:

- the generator emits the intended YX and XY candidates for every admitted
  scale;
- no additional production candidate creates a one-coordinate escape at
  capacity \(2p\);
- candidate deduplication and canonical tie-breaking preserve the asserted
  state identities;
- compiler event, path-length, resident-memory, and mesh-size bounds admit the
  claimed scale.

## Runtime legality and transduction blockers

The abstract construction contains two nontrivial merge operations.

In \(AA\), value 1 transits through \(s_0\), which is the source PE of value 0.
The abstract \(2p\) schedule requires that PE to retain its local value, accept
the incoming transit value, combine them, and emit one packed batch.

In \(II\), the ordinary transit PE \(q_I=(m,0)\) retains value 0 until value 1
arrives and then emits a packed batch.

Geometric route legality does not prove either operation is executable.
Production IR and runtime validation must establish:

- that a value may transit through another value's source PE;
- that local-plus-transit and transit-plus-transit payloads may be merged;
- that packet headers and common-consumer semantics permit packing;
- that the merge PE has at least \(2p\) resident words plus implementation
  overhead;
- that the consumer can recover the two logical QEq values;
- that emitted packetization uses one batch, rather than two coincident
  batches, on the claimed shared suffix.

Even if those checks pass, launched-batch reduction is not automatically a
cycle reduction. At capacity \(2p\), the theorem ties occupied epochs and
maximum directed-link batches while reducing total launched batches. Distributed
links may perform those batches concurrently. A simulator performance claim
therefore requires an independently frozen runtime estimand and cannot be
deduced from this theorem.

## Evidence and claim ladder

The result must be reported at the highest level whose gate has actually
passed:

1. **Abstract theorem:** the all-\(m\), restricted-four-state proof above.
2. **Bounded production verification:** exact generator, verifier, and oracle
   receipts for \(m=1,2,3\) and \(p=1,2\).
3. **Runtime mechanism:** emitted routes and a homologous packet, flit,
   routed-batch, or link-activity endpoint confirm the modeled merge.
4. **Fabric Simulator performance:** a preregistered capacity interaction
   demonstrates a cycle or throughput effect against A1 and null controls.
5. **Chemistry relevance:** frozen QEq cohorts contain the motif or retain its
   effect under matched chemistry-derived background traffic.
6. **WSE-3 hardware:** the frozen experiment is reproduced on physical
   hardware.

Passing one level does not imply any later level. At this version, only the
abstract theorem and the explicitly bounded production checks are in scope.
