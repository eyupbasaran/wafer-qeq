# Experiment 017 Rectilinear Strict-Pair Theorem, Version 1

Date: 2026-07-27

Status: abstract theorem, finite structural registry, independent exact-model
verification, non-frozen production-source probe record, and a bounded
synthetic device-IR lowering test. This is not a CSL compilation, Fabric
Simulator, chemistry-performance, or WSE-3 hardware result.

## Claim boundary

This note proves an infinite rectilinear family in a restricted four-state
fixed-path batching model. It then identifies the finite registered domain and
reports a current development probe of the production candidate portfolio.
These are distinct evidence levels.

The theorem does not prove that:

- the production generator emits only the four theorem paths;
- the production optimizer returns the literal state label \(AA\);
- every registered family member lowers to executable device IR;
- two source-distinct values can merge at runtime;
- fewer abstract batches imply fewer Fabric Simulator cycles;
- the construction occurs or remains beneficial in chemistry-derived QEq
  traffic;
- any result transfers to physical WSE-3 hardware.

The production probe described below is synthetic development evidence. Its
tool and source receipt are not frozen, so its observations must not be entered
as confirmatory outcomes.

## Construction

Fix positive integers \(a,b,c,p\). Let

\[
D=2a+b+2c,\qquad R=a+b+c.
\]

The canonical lifted template has width \(a+b+1\) and height \(2c+1\), with
coordinate maps

\[
(0,1,2)\mapsto(0,a,a+b)
\]

in \(x\), and

\[
(0,1,2)\mapsto(0,c,2c)
\]

in \(y\). The active routes occupy only the bounding box

\[
\{0,\ldots,a+b\}\times\{0,\ldots,c\}.
\]

The upper strip \(c<y\leq 2c\) is frozen template padding. It is not a parent
selection axis.

Use common consumer and distinct sources

\[
t=(0,0),\qquad s_0=(a,c),\qquad s_1=(a+b,c).
\]

For each value, register one YX incumbent and one XY alternative:

\[
\begin{aligned}
I_0 &: (a,c)\downarrow(a,0)\leftarrow(0,0),\\
A_0 &: (a,c)\leftarrow(0,c)\downarrow(0,0),\\
I_1 &: (a+b,c)\downarrow(a+b,0)\leftarrow(0,0),\\
A_1 &: (a+b,c)\leftarrow(0,c)\downarrow(0,0).
\end{aligned}
\]

Each segment denotes its complete expansion into unit directed mesh edges.
States are ordered

\[
(II,AI,IA,AA),
\]

with the first letter selecting value 0's path.

For batch capacity \(C\), minimize the lexicographic abstract objective

\[
O_C=(E_C,B_C,L_C,H,T),
\]

where:

- \(E_C\) is occupied epochs;
- \(B_C\) is total launched directed-edge batches;
- \(L_C\) is maximum total batches on any directed link;
- \(H\) is payload word-hops;
- \(T\) is transit-resident words.

The abstract action model permits waiting, forbids same-value same-epoch
forwarding, permits at most one outgoing and one incoming batch per PE per
epoch, treats incoming and outgoing PE resources as distinct, and permits at
most one batch per directed link per epoch. Two \(p\)-word values with the same
remaining path may share a batch only when \(2p\leq C\). Merge PEs are assumed
to have sufficient abstract resident capacity.

## Theorem

For every positive \(a,b,c,p\), the registered four-state construction has:

1. legal simple monotone shortest paths, with per-value equal hop counts;
2. directed overlap signature

   \[
   (a,0,0,a+c);
   \]

3. exact capacity-\(2p\) objectives

   \[
   \begin{aligned}
   O_{2p}(II)&=(R,a+b+2c,1,pD,p(D-2)),\\
   O_{2p}(AI)&=(R,D,1,pD,p(D-2)),\\
   O_{2p}(IA)&=(R,D,1,pD,p(D-2)),\\
   O_{2p}(AA)&=(R,R,1,pD,p(D-2));
   \end{aligned}
   \]

4. exact capacity-\(p\) objectives

   \[
   \begin{aligned}
   O_p(II)&=(R,D,2,pD,p(D-2)),\\
   O_p(AI)&=(R,D,1,pD,p(D-2)),\\
   O_p(IA)&=(R,D,1,pD,p(D-2)),\\
   O_p(AA)&=(R,D,2,pD,p(D-2)).
   \end{aligned}
   \]

Consequently,

\[
O_{2p}(AA)<O_{2p}(II)<O_{2p}(AI)=O_{2p}(IA).
\]

Thus \(II\) is a strict one-coordinate local minimum and \(AA\) is the unique
minimum of the restricted four-state neighborhood. A strict-descent A1 search
initialized at \(II\) cannot move, while A2 can take the joint move to \(AA\).

At capacity \(p\),

\[
O_p(AI)=O_p(IA)<O_p(II)=O_p(AA).
\]

The batch-packing pair advantage disappears, and a single-coordinate move
already reaches a mixed-state minimum.

## Proof

### Route legality and equal hops

Every unit step decreases \(x\) or \(y\), remains inside the active bounding
box, and approaches \(t\). Each route is therefore simple and monotone.

The source distances are

\[
d(s_0,t)=a+c,\qquad d(s_1,t)=a+b+c.
\]

Both registered paths for value 0 have \(a+c\) hops, and both paths for value 1
have \(a+b+c\) hops. They attain their Manhattan lower bounds. Every state has
exactly

\[
(a+c)+(a+b+c)=D
\]

role-edge incidences.

### Directed overlap

In state \(II\), the paths share exactly the bottom suffix from \((a,0)\) to
\(t\), of length \(a\).

The mixed states share no directed edge. In state \(IA\), \(A_1\) passes through
the vertex \(s_0\), but \(I_0\) leaves that vertex vertically while \(A_1\)
continues horizontally. Vertex coincidence is not directed-edge overlap.

Finally, \(A_0\) is the complete suffix of \(A_1\) from \(s_0\) to \(t\), with
length \(a+c\). Hence

\[
(k_{II},k_{AI},k_{IA},k_{AA})=(a,0,0,a+c).
\]

### Epoch lower bound and attaining schedules

Every state contains value 1's \(R\)-hop path, so \(E_C\geq R\).

The mixed states attain \(R\) by launching both values immediately along
edge-disjoint paths.

For \(II\) at capacity \(2p\), value 0 reaches

\[
q_I=(a,0)
\]

after \(c\) epochs and waits. Value 1 reaches \(q_I\) after \(c+b\) epochs.
They then traverse the shared \(a\)-edge suffix as one packed batch per edge,
finishing at epoch \(c+b+a=R\).

For \(AA\) at capacity \(2p\), retain value 0 at \(s_0\). Value 1 reaches
\(s_0\) after \(b\) epochs. The values then traverse the common \(a+c\)-edge
suffix as one packed batch per edge, again finishing at \(R\).

At capacity \(p\), launch both values immediately in either overlap state.
Value 0 remains \(b\geq1\) epochs ahead along the shared suffix. Thus the
values never require the same directed link in the same epoch, and value 1
finishes at \(R\).

These schedules attain the lower bound, proving \(E_C=R\) for all states at
both capacities.

### Batch and link-count lower bounds

At capacity \(2p\), every singly used directed edge requires one batch, and
each shared edge can carry both values in one batch. A state with \(k\) shared
edges therefore has the lower bound

\[
B_{2p}\geq D-k.
\]

The schedules above pack every shared suffix edge and attain this bound.
Substitution gives

\[
(B_{II},B_{AI},B_{IA},B_{AA})
=(a+b+2c,D,D,a+b+c).
\]

Every used directed edge carries exactly one batch, so \(L_{2p}=1\).

At capacity \(p\), each \(p\)-word value fills a batch, so every role-edge
incidence requires a separate batch:

\[
B_p=D.
\]

Shared links carry two batches in \(II\) and \(AA\), while mixed-state links
carry one. Therefore

\[
(L_p(II),L_p(AI),L_p(IA),L_p(AA))=(2,1,1,2).
\]

### Word-hop and transit terms

The state-invariant word-hop term is

\[
H=pD.
\]

A path of length \(\ell\) has \(\ell-1\) nonterminal vertex occurrences.
Counting words separately for each value gives

\[
T=p[(a+c-1)+(a+b+c-1)]=p(D-2).
\]

Combining these identities proves all objective tuples and their lexicographic
ordering.

## Essential-pair interaction

At capacity \(2p\), the unilateral batch penalty relative to \(II\) is exactly

\[
B(AI)-B(II)=B(IA)-B(II)=a>0.
\]

The coordinated gain is exactly

\[
B(II)-B(AA)=c>0.
\]

The second-order batch interaction is

\[
\begin{aligned}
\mathcal I_B
&=B(AA)+B(II)-B(AI)-B(IA)\\
&=-(2a+c)<0.
\end{aligned}
\]

Thus \(a\) controls the one-coordinate barrier, \(c\) controls the coordinated
gain over the incumbent, and \(b\) varies source separation and route scale
without changing either quantity.

## Finite registered domain

Experiment 017 registers all positive triples satisfying

\[
2a+b+2c\leq16.
\]

Let \(s=a+c\). Then \(s=2,\ldots,7\), there are \(s-1\) ordered positive
\((a,c)\) pairs, and

\[
1\leq b\leq16-2s.
\]

Therefore the number of registered parents is

\[
\sum_{s=2}^{7}(s-1)(16-2s)
=12+20+24+24+20+12
=112.
\]

The canonical order is

\[
(a+c,a,c,b).
\]

Payload, capacity, state, translation, rotation, reflection, inactive padding,
and repeated execution are child arms or transforms, not new parents.

With \(p\in\{1,2\}\), capacities \(p\) and \(2p\), and four states, the registry
contains

\[
112\cdot2\cdot2\cdot4=1792
\]

abstract cells. This is a combinatorial cell count, not a claim of statistical
independence.

## Outcome-blind 36-parent core

The confirmatory core is selected without outcomes or hashes.

Choose

\[
s=a+c\in\{2,4,6\}.
\]

For every ordered positive pair \((a,c)\) with that sum, let

\[
B_s=16-2s
\]

and select

\[
b\in
\left\{
1,
\left\lceil\frac{B_s}{3}\right\rceil,
\left\lceil\frac{2B_s}{3}\right\rceil,
B_s
\right\}.
\]

This gives:

| \(s\) | Ordered \((a,c)\) pairs | Selected \(b\) | Parents |
|---:|---:|---|---:|
| 2 | 1 | \(1,4,8,12\) | 4 |
| 4 | 3 | \(1,3,6,8\) | 12 |
| 6 | 5 | \(1,2,3,4\) | 20 |
| **Total** | 9 |  | **36** |

The rule covers balanced and asymmetric barrier/gain configurations and four
source-separation levels per ordered \((a,c)\) pair. Hashes bind the selected
records after selection and are never used as selection entropy.

## Square subfamily

Setting

\[
a=b=c=m
\]

gives

\[
t=(0,0),\qquad s_0=(m,m),\qquad s_1=(2m,m),
\]

on the canonical \((2m+1)\times(2m+1)\) template mesh. The overlap signature
becomes

\[
(m,0,0,2m),
\]

which is the previously stated square strict-pair family.

Under the finite edge bound,

\[
D=5m\leq16,
\]

so the registered square members are exactly \(m=1,2,3\).

## Independent structural verification

The outcome-free registry binds 112 members, the 36-parent core, and all 1792
abstract cells. Its canonical registry facts are:

- canonical byte count: `628797`;
- SHA-256:
  `5744c35ffc0f34bae6a342ab94aa388cdd64f8b4405950f8db8e46acf282ec79`.

The authority-independent verifier reconstructs the complete closed registry
without importing the producer or `waferqeq_compiler`. It independently
enumerates synchronous fixed-path epoch actions with waiting, separate
incoming/outgoing PE resources, no same-value same-epoch forwarding, and
directed-link batch counts.

The development replay verified 112 members, 36 core parents, and 1792 cells.
Its canonical receipt SHA-256 is
`4264a6674aa08b212ec872a4b0b0e53a273bc7bd65ba2a14c6e4a4c19711c3fc`.
This verifies the abstract registry and action model only.

## Current production-source probe

The current development probe uses the production candidate generator and
exact source-level optimizer over the 36 core parents and both
\(p\in\{1,2\}\). Its planned tool path is
`tools/run_experiment017_rectilinear_production_probe.py`. The tool and source
receipt are not yet frozen, so the following are development observations, not
confirmatory results.

### Capacity \(2p\)

For every one of the 36 parents, at both payload sizes, strict descent with
`max_values_per_move=1` retains the initial \(II\) schedule. This is the
production-portfolio-local A1 barrier. It is not a proof over all routing
trees.

With `max_values_per_move=2`, the returned scientific five-tuple matches the
registered literal-\(AA\) tuple for all 36 parents. The canonical returned
state is literally \(AA\) for 33 of 36 parents. Three parents instead return a
canonically preferred tied state \(C_0+C_1\), where \(C\) denotes
`congestion-priced-terminal-attachment`:

| \((a,b,c)\) | Canonical A2 state | \(p=1\) scientific tuple | \(p=2\) scientific tuple |
|---|---|---|---|
| \((2,1,2)\) | \(C_0+C_1\) | \((5,5,1,9,7)\) | \((5,5,1,18,14)\) |
| \((2,1,4)\) | \(C_0+C_1\) | \((7,7,1,13,11)\) | \((7,7,1,26,22)\) |
| \((3,1,3)\) | \(C_0+C_1\) | \((7,7,1,13,11)\) | \((7,7,1,26,22)\) |

Each listed tuple equals the corresponding literal-\(AA\) scientific tuple.
Canonical state bytes, not the five-component objective, decide these ties.
Accordingly, the source probe supports a 36-of-36 tuple-level paired escape,
but only a 33-of-36 literal-state-label match.

### Capacity \(p\)

The final A1 and A2 scientific five-tuples agree for all 36 parents at both
payload sizes. Final schedule bytes agree for 35 of 36.

The sole byte mismatch is \((a,b,c)=(2,1,4)\):

- A1 returns \(I_0+C_1\);
- A2 returns \(C_0+Y_1\);
- \(Y\) is a dynamically generated `pruned-yx` candidate;
- both return \((7,13,1,13,11)\) for \(p=1\);
- both return \((7,13,1,26,22)\) for \(p=2\).

Thus the capacity-\(p\) scientific negative control agrees 36 of 36, while the
stronger byte-identity nuisance condition agrees 35 of 36. The exceptional
parent must not be silently counted as byte-matched.

These observations show why theorem-state labels, scientific objective tuples,
and canonical production bytes must be analyzed separately. Congestion
candidates do not refute the restricted theorem; they change the production
equivalence class and canonical endpoint.

## Evidence ladder and unresolved gates

### Level 1: abstract theorem

The geometry, overlaps, schedules, objective formulas, strict-pair interaction,
112-parent domain, and outcome-blind 36-parent selection are mathematical
claims proved in this note.

### Level 2: structural registry and independent action verifier

The canonical registry and authority-independent verifier bind and check the
finite abstract instances. They do not invoke production candidate generation.

### Level 3: production-source probe

The current development probe checks the source candidate portfolio and exact
optimizer. Before evidence use, its tool, dependencies, environment, inputs,
and receipts require source closure and freezing.

### Level 4: device-IR lowering

The exact \(m=1\) \(II\) and \(AA\) fixtures have been lowered and verified
against a synthetic device-image contract. The bounded regression exercises
both transit-plus-transit packing and resident-value-plus-transit packing.
It establishes that the current generic `DeviceScheduleIR` allocator and
verifier can represent those two source patterns. It does not compile CSL,
launch a runtime, verify a real image binding, or establish family-wide
lowering.

Still required:

- prove that another value may transit through \(s_0\);
- extend the lowering gate from the \(m=1\) fixtures to the frozen family;
- prove merge-resident capacity and unpacking semantics;
- bind emitted routes and packetization to the registered paths and batches.

### Level 5: Fabric Simulator runtime and performance

No Fabric Simulator outcome is reported. A homologous packet, flit,
routed-batch, or link-activity endpoint must verify the mechanism before any
performance interpretation.

The abstract theorem ties occupied epochs and maximum directed-link batches at
capacity \(2p\) while reducing total launched batches. Distributed links may
operate concurrently. Therefore the theorem does not imply lower simulator
cycles or higher throughput.

### Level 6: chemistry relevance

No chemistry claim follows from geometric similarity. A frozen QEq cohort must
show motif occurrence or preserve the effect under matched chemistry-derived
background traffic and numerical-correctness constraints.

### Level 7: physical WSE-3

Fabric Simulator evidence would still not be physical hardware evidence. A
WSE-3 claim requires a separately frozen and reproduced device experiment.

## Safe conclusion

The rectilinear construction is an exact infinite restricted-neighborhood
strict-pair family with independently checked finite instances. Its registered
36-parent core is deterministic and outcome-blind. Current production-source
behavior preserves the A1 barrier and tuple-level A2 escape across the core,
while exposing canonical congestion ties that prevent a literal-state or
byte-identity overstatement.

The result is presently a theorem plus source-level mechanism candidate with a
bounded synthetic device-IR representation check. It is not evidence of
executable packet merging, Fabric Simulator speedup, chemistry benefit, or
WSE-3 hardware performance.
