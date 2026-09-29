# A2 packing-capacity transduction protocol v1

Status: **prefreeze; no Fabric Simulator outcome is authorized**

The authoritative machine-readable contract is
`a2-packing-capacity-transduction-protocol-v1-prefreeze.json`. It covers the
Experiment017 3-by-3 strict pair only. The earlier generic
epoch-transduction candidate remains historical context; its unconditional
epoch/cycle sign gate is not applicable when the exact primary construction
ties on epochs and first differs on launched batches.

## Frozen development prediction

With row-major `rank=3y+x`, the consumer is `PE0`, sources are `PE4` and
`PE5`, and the registered paths are:

```text
I0 4->1->0       A0 4->3->0
I1 5->2->1->0    A1 5->4->3->0
```

The incumbent families are `pruned-yx`; the alternatives are the sole unique
generated `pruned-xy` candidates. Directed cross-role overlap in state order
`II,AI,IA,AA` is `1,0,0,2`.

For objective order `(epochs,batches,max-link-batches,word-hops,transit)` and
positive integer payload `p`, the exact development predictions are:

```text
capacity 2p: II=(3,4,1,5p,3p), AI=IA=(3,5,1,5p,3p),
             AA=(3,3,1,5p,3p)
capacity p:  II=AA=(3,5,2,5p,3p), AI=IA=(3,5,1,5p,3p)
```

Thus A1 is trapped at `II` and A2 reaches `AA` only at capacity `2p`. At
capacity `p`, both widths must emit byte-identical canonical `IA`. An
`AI`/`IA` mismatch invalidates the control despite the objective tie.

These statements are exact abstract/compiler development results. They are
not Fabric Simulator, chemistry-prevalence, end-to-end QEq, or physical WSE-3
results.

## Simulator estimands

An epoch tie is `non-informative`: it is neither concordant nor discordant
with cycles. Before any outcome is visible, the study must select one
homologous activity endpoint from routed-batch events, packets, flits, or
directed-link activity. Cycles cannot substitute for that endpoint.

For the selected activity `M`, define:

```text
Delta_M(C) = M(A2,C) - M(A1,C)
I_M = Delta_M(2p) - Delta_M(p)
```

The simulator-mechanism alternative is `I_M<0`. Separately:

```text
Delta_C(C) = cycles(A2,C) - cycles(A1,C)
I_C = Delta_C(2p) - Delta_C(p)
```

The simulator-performance alternative is `I_C<0`. A cycle tie can preserve
only a lower-level abstract or mechanism result. A cycle regression rejects
the performance claim.

## Control and isolation boundary

The current 4-by-5 artifact is structural-only. It does not establish an
essential pair, A2-over-A1 advantage, production-generator presence, or
simulator eligibility. A matched executable sham and endpoint-native
equivalence margin must be frozen prospectively before a sham-null claim can
be tested.

Every simulator comparison requires one compiled generic engine, identical
placement/resources/environment, an exclusive simulator lock, cold resets,
fixed repeat count and run order, and retained failures. Concurrent simulator
experiments are forbidden.

## Claim ladder

Evidence advances independently through:

1. abstract strict-pair theorem;
2. exact optimizer/compiler implementation;
3. Fabric Simulator mechanism;
4. Fabric Simulator cycle/throughput performance;
5. chemistry occurrence and end-to-end QEq relevance; and
6. physical WSE-3 hardware.

No level implies the next. Activation remains blocked on repository/source
closure, endpoint selection, the frozen parent table, executable-control
resolution, Linux/generic-CSL readiness, isolated simulator custody, and
externally reviewed analysis bytes.
