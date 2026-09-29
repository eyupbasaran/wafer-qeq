# A2 exact one-/two-value neighborhood oracle

Status: synthetic development kernel; unactivated and permanently
evidence-ineligible.

## What is implemented

`src/waferqeq_compiler/a2_joint_optimizer.py` now evaluates a deterministic
registered neighborhood with `max_values_per_move` equal to one or two.  For
each incumbent it:

1. regenerates the unique nonidentity tree candidates for every value in the
   fixed family order `pruned-xy`, `pruned-yx`, `shortest-path-union`, and
   `congestion-priced-terminal-attachment`;
2. evaluates all one-value candidates in increasing value/family order;
3. when width two is enabled, evaluates the Cartesian products for every
   increasing pair of active value IDs, with both component candidates derived
   from the same incumbent;
4. repacks and causally reschedules the complete workload with the full
   fixed-tree exhaustive A2 oracle; and
5. accepts only the best strict decrease in
   `(epochs, batches, max-link batches, word-hops, transit words,
   canonical state bytes)`.

The two-value neighborhood is exact over this registered candidate portfolio.
It is not the set of all legal tree pairs.  Neither a result nor a certificate
may claim all-pair tree locality, all-tree locality, global joint optimality,
validation eligibility, or device evidence.

The candidate-neighborhood record is content-addressed.  For width two its
SHA-256 is:

```text
de7e512eec5ce29c4dc1d3f5cab3c24ae344fa03d31ddec44293adfbe7cd6e93
```

The development authority and optimizer-scope schema were bumped to version
two rather than silently changing the earlier scope.

## Certification and boundedness

Production enumeration and certification use separately coded paths.
Certification independently reconstructs the candidate families, exact
one-/two-value order, changed value indices, fixed-tree solves, verifier-derived
objectives, dispositions, strict descent chain, cache accounting, and terminal
reason.

Candidate identities are streamed.  The implementation retains only the
per-value candidate cache and the trials actually reached; it does not
materialize the quadratic pair-product identity set before the solve cap.
Certification consumes each recorded identity plus one lookahead identity to
distinguish a complete group from a legitimate solve-cap prefix.  Local
completion and cap checks inspect only the next reconstructed identity.

This closes two concrete red-team failures:

- an eager pair product could perform cubic tree-tuple work before the fixed
  solve cap; and
- a corrupted production candidate generator could previously agree with a
  co-mutable certification path.

The remaining trust boundary is explicit: both paths run in one untrusted
development Python environment and share lower-level family constructors.
External source identity, immutable repository provenance, and activation
authority remain separate prerequisites.

## Decisive packing-synergy witness

The permanent 3-by-2 development fixture has two payload-one values.  Both
incumbent trees use XY routes and pack together on their shared prefix.  Each
value has exactly one registered nonidentity candidate, `pruned-yx`.

Exact objectives are:

| State | `(E, B, L, H, R)` |
|---|---:|
| incumbent XY/XY | `(3, 4, 1, 5, 3)` |
| reroute only value 0 | `(3, 5, 1, 5, 3)` |
| reroute only value 1 | `(3, 5, 1, 5, 3)` |
| simultaneous YX/YX | `(3, 3, 1, 5, 3)` |

Thus neither constituent single move improves even the complete selection
tuple, while the pair strictly reduces launched batches.  The pair creates
this three-batch schedule:

```text
epoch 0: 0 -> 3  values {0,1}
epoch 1: 3 -> 4  values {0,1}
epoch 2: 4 -> 5  value  {1}
```

The v2 replay has seven retained attempts, four unique fixed-tree solves, one
strict pair descent, and result SHA-256:

```text
6231789bdff7d71dc527405ca3a3cc3b25125365c5d48655753467f0432e1ec8
```

A second independently constructed seven-event fixture exercises a different
mechanism: either single reroute merely transfers a three-batch directed-link
bottleneck, while the pair reduces both occupied epochs and peak link batches
from three to two.  It is a development mechanism check, not a prevalence
estimate.

## Verification snapshot

At this audit point:

- focused optimizer, pair-witness, and streaming red-team tests: 39 passed;
- all `test_a2*.py` tests: 210 passed;
- Ruff over `src` and `tests`: passed.

Content hashes:

```text
optimizer  ec01a2a4c7d6d1f8bca05fd39c5e2ec4c65712cea624c983baa71c206d8af8bc
witness    666a2107665c92203f001cf6f1f692cf8f23f33a4305801678533542dfd770ef
red-team   f4cd15593240f91fd100d167ac9845fe4e76843f24eeb0554a87b73f957ad1ac
```

These are engineering verification results only.  No validation or held-out
case, CSL compiler, Fabric Simulator, or WSE-3 system was used.

## Scientific use

This tiny exhaustive pair neighborhood is the differential oracle for the
next scalable algorithm.  The scalable method should rank a small critical
frontier of pair proposals, while this oracle supplies the complete registered
pair optimum, optimal tie set, and exact regret component on small cases.
Move arity and selector shortlist width must remain distinct experimental
variables.
