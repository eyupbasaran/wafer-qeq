# A2 fixed-tree full-objective oracle boundary

The exhaustive fixed-tree dynamic program is a development-only truth path
for tiny instances.  The currently validated boundary is at most 16 transfer
events.  A completed run minimizes, in order, occupied epochs, total batches,
maximum batches on one directed link, and exact A2 semantic-state bytes.  The
payload-word-hop and transit-resident-word components are invariants once the
workload and multicast trees are fixed.

For each event mask and epoch layer, the frontier first removes states with a
higher total batch count and retains every distinct directed-link count vector
at the minimum total.  Equal mask/vector states retain the path with the
smallest exact semantic bytes.  Canonical bytes are an identity-only
deterministic tie-break; they are not a scientific performance metric.

Every result is bound to exact workload, tree, and abstract-profile digests.
If an event, action-generation, or retained-layer cap is reached, the result
makes no feasibility or optimality claim.  The independent MILP agreement
path cross-checks epochs and total batches only; it does not prove the maximum
link metric or semantic witness identity.

This oracle does not read or authorize validation or held-out cohorts.  It is
not evidence authorization, and it makes no CSL legality, Fabric Simulator,
WSE-3 cycle, or physical-hardware claim.  Caller-configured cases beyond the
validated 16-event development boundary are outside the documented claim.
