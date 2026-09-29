# WSE abstract multicast schedule IR v1

Status: implemented and adversarially tested host foundation. It is not a
production compiler, a CSL image verifier, or a physical-cycle model.

Authority: `docs/paper/ACCEPTANCE_PLAN_2026-07-25.md` and
`docs/paper/NEXT_MOVES_2026-07-25.md`.

## Exact scope

Version 1 separates three content-addressed objects:

1. a logical multicast workload with a rectangular PE mesh, value sources,
   exact terminal sets, and payload widths;
2. an abstract schedule with one directed adjacent-link arborescence per
   value and packed transfers assigned to causal epochs and slots; and
3. an externally reviewed abstract profile containing slot, batch, aggregate
   injection/acceptance, named-resource, and resident-word limits.

The schedule contains only the profile SHA-256. It cannot raise its own limits
or invent a resource name and self-certify. Full verification requires the
profile as a separate argument and recomputes its digest.

The three schema identities are:

```text
waferqeq.wse-multicast-workload       version 1
waferqeq.wse-multicast-schedule       version 1
waferqeq.abstract-link-slot-profile   version 1
```

Canonical encoders use sorted, compact, finite ASCII JSON. Strict decoders
reject missing or unknown fields, duplicate JSON fields, booleans used as
integers, unsupported versions, noncanonical bytes, and nested digest
mismatches. Encode/decode/encode must be byte-identical.

Implementation:

```text
src/waferqeq_compiler/ir.py
src/waferqeq_compiler/codec.py
src/waferqeq_compiler/verify.py
src/waferqeq_compiler/bounds.py
```

## Causal semantics

An epoch is a dependency barrier. A value sent in epoch `e` must be resident
at the sender at the start of `e`; every delivery becomes usable only in the
next epoch. Slots serialize abstract resources but never create another
forwarding opportunity.

Occupied epochs must be exactly `0..E-1`. This makes the representation
canonical and prevents a pathological epoch identifier from causing a loop
over empty epochs.

## Verification split

`verify_semantics(schedule)` proves the following abstract facts without using
resource limits:

- exact demand/tree identity, roots, and terminal sets;
- directed mesh-adjacent connected arborescences;
- root indegree zero and one parent for every other tree node;
- every tree edge scheduled exactly once;
- valid packed value IDs and adjacent transfer links;
- canonical contiguous epochs and epoch-start causality;
- no duplicate delivery; and
- final abstract residency exactly equal to the route-tree nodes.

`verify_schedule(schedule, profile=profile)` additionally proves the schedule
against the hash-bound profile:

- slot and packed-word limits;
- known named resources and their per-PE/per-step capacities;
- directed-link exclusivity;
- aggregate per-PE send and receive limits; and
- mandatory resident **word** capacity, not a dimensionally invalid value
  count.

The report labels this scope `abstract-link-slot-v1`. It explicitly records
that the following remain unverified:

```text
active/envelope masks
packing and terminal deposition slots
colors and router configuration
queues and task IDs
DSRs and microthreads
buffers and pending receives
descriptor and local-memory bytes
storage allocation and liveness
```

Therefore v1 must not be described as a WSE image-legality certificate.

## Initial safe lower bounds

The current evaluator validates every explicit tree before computing any
route-dependent quantity and uses exact integer ceiling division. It reports:

- shortest source-to-terminal Manhattan dilation;
- source injection and terminal receiver-acceptance words;
- every full horizontal and vertical directed-axis cut;
- every singleton directed cut, including an indivisible-record bound;
- fixed-tree depth over all route nodes, including nonterminal branches;
- maximum fixed directed-link, sender-PE, and receiver-PE word loads;
- fixed directed-link and per-PE batch diagnostics; and
- an abstract-profile epoch lower bound with separate component values.

The epoch bound is valid only under the referenced abstract link/slot profile.
It is not a prediction of simulator or hardware cycles.

Still required for the paper-grade formal engine:

- rectangle and richer cut separation;
- fractional directed-Steiner or multicast-flow relaxation and certificate;
- launch/task and weighted conflict-graph bounds;
- precedence-path bounds with calibrated operation weights;
- an exact tiny-instance optimizer; and
- exhaustive comparison of every bound against independently enumerated
  feasible schedules.

## Frozen M4 compatibility fixture

The Experiment 008 adapter imports the 105 frozen M4 terminal sets and trees,
constructs 14 horizontal plus 6 vertical causal epochs, and lowers the generic
IR back into all 11 legacy arrays byte-for-byte.

The importer recomputes the legacy fingerprint from the supplied object. It
requires:

```text
computed fingerprint == caller-supplied fingerprint == frozen fingerprint
```

It then compares every supplied legacy array with generic lowering. A caller
cannot corrupt `x_min`, a mask, membership, required terminals, or a tree and
borrow the frozen digest.

Pinned digests:

```text
legacy M4 compatibility
8dab953f6ba2feb7e2dcbd2b999004932a98422ff0533021110641b6c2e510d3

abstract M4 profile
fc3536b1a8105d633fbbaf8f40020e6294fc45cc781fbfd4c25afceeda386964

generic schedule IR
85195420b99a409babe4c789daa48c18cb9dbcb4c1f617aac10e078eddc5950b
```

Verified abstract schedule counts:

```text
values                              105
tree edges                        6,288
physical transfer batches         2,017
causal epochs                         20
required memberships              4,253
transit-only memberships          2,140
maximum resident values              98
maximum resident payload words      196
profile resident-word capacity      210
maximum batch words                  30
```

Pinned initial bound/diagnostic values:

```text
shortest-path dilation                         19 hops
fixed-tree dilation                            19 hops
maximum source injection                        2 words
maximum receiver acceptance                   132 words
maximum full-axis cut average                  28 words/link
maximum singleton cut, word relaxation         47 words/link
maximum singleton cut, indivisible records     48 words/link
maximum fixed directed-link load              134 words on 68->83
maximum fixed sender workload                 248 words
maximum fixed receiver workload               194 words
maximum directed-link batch count              14
maximum sender-PE batch count                   24
maximum receiver-PE batch count                 20
abstract-profile epoch lower bound              19
implemented M4 causal epochs                    20
```

These characterize one dense CHO105 compatibility fixture. They do not prove
optimality, scalability, simulator speed, physical-WSE performance, or a
useful chemistry regime.

## Next gate

The next compiler milestone is an independently checked exact tiny-instance
oracle plus stronger flow/cut/conflict bounds. In parallel, IR v2 must add
logical placement, terminal slots, pack/unpack maps, active envelopes,
precedence, storage liveness, and a pinned WSE image profile before any claim
of executable CSL legality.
