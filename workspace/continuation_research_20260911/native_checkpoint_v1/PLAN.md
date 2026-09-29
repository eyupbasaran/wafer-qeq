# Accurate-checkpoint feasibility: preserve row order and count real phases

11 September 2026. Continue the user-authorized investigation after the qualified
reduction-packing primitive. This bounded unit precedes any new VM compilation.
No full checkpoint or new native transport is implemented or authorized by this
document itself. Preserve existing code, results, reports and presentations.

## Work in this unit

1. Independently inspect the frozen native192 stationary 24-by-24 matrix blocks
   on an 8-by-8 PE grid. Count actual row/block lengths and minimum state storage.
2. Reconcile a dependency-preserving, non-speculative collective-phase ledger for
   both completed linear-q and auxiliary-seeded controls, including bootstrap.
   Apply the same competent packing rules to both. These are prospective phases,
   not measured native collective calls; protocol barriers remain extra.
3. Qualify a host model of horizontal Kahan state transfer against independent
   exact-integer canonical-row replay. Use exactly the existing s, t and q bit
   vectors from the preserved native192 fixture. Freeze code and tests before
   one bounded actual fixture invocation. No tuning or new reference solves.
4. Specify the actual native transport and ownership handoffs. Do not launch
   a partially specified asynchronous route merely because the host arithmetic
   model passes.

## Host model contract

The matrix remains in its original native compressed-column blocks. Each PE
updates 24 indexed row states, processing local columns in ascending order.
For each represented coefficient: product=RN32(H*q), adjusted=RN32(product-c),
updated=RN32(s+adjusted), c=RN32(RN32(updated-s)-adjusted), s=updated. Incoming
(s,c) moves x=0 through x=7, starting (+0,+0). Absent entries perform no operation.
The final output is s only. Every block prefix state, including empty blocks,
must match an independently traversed canonical global-row oracle.

Decode the native matrix against all7,180 preserved coordinate/value triples.
Use source_y_rows mapping for the dense local row, not its compressed slot.
Check 3*8*8*24*2=9,216 prefix-state words and3*192=576 final output words.
The actual model uses3 H applications; the independent oracle uses3 audit-only H
applications. All replay arithmetic rejects subnormal operands/exact nonzero
subnormal intermediates, overflow and nonfinite values. Do not infer SDK rounding
or compiler instruction selection from a host PASS.

Negative synthetic tests cover reversed block order, reset correction at a block
boundary, final sum+correction, compressed-row confusion and empty blocks. No
comparison of Python wall times is a performance result.

Pinned fixture manifest:
`09aecea930efa714498ee051c46143e768b63abf1e92cbde154081f559fc3f47`;
arrays: `9a1ba08d3076c099774994467beb814ed9c7b08c318a9ebd5845805d6ee01d18`.
The fixture is an arithmetic principal slice, not a self-contained chemical system.

## Native execution boundary

Canonical state carry cannot be obtained by merging existing north/south partial
sums. The new transport needs column-local q availability, physical send/receive
completion, horizontal carry, and return-to-row-owner stages. A Q_READY protocol
barrier is additional to five checkpoint mathematical reduction phases. The
dataflow must forbid queue/DSR overlap and buffer reuse before send completion.

Stop before native execution if ownership, order, buffer lifetime, route reset
or resource allocation cannot be specified. A host proof does not qualify a
native checkpoint, accepted charge endpoint or solver speedup. The remaining
projection/division/sqrt/decision operations need their own explicit native
arithmetic contract and intermediate-output checks before full integration.
