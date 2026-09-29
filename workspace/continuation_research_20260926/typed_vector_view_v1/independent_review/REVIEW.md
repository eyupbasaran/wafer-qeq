# Independent review: typed compact-vector view

26 September 2026. Local source and host-representation review only.

## Decision

**GO for a bounded compile-only ablation**, subject to the sequencing and time
conditions in `../PLAN.md`. No source-level blocker was found. This is not
approval of runtime correctness, aliasing behavior in emitted code, or a speedup.
Finish, independently accept and actually acknowledge the current prevalidated
pair first. Its phase measurements should determine whether this remains useful.

Reviewed candidate manifest SHA-256:
`2ba9c4a63bfea6625ce3eb1ebbaf77a8272b2fc7089c88da4c2a28ed69547d23`.
Kernel SHA-256:
`3ba4505b86d10d608af70503db85baf4bb4c8499bdbdc349fb3ad53e58a7b39e`.
Parent manifest:
`5644f33dafcd8c440eda0060fc3b00236daff963e2803eb14c5b23c99633bc18`.

## Why the source transformation is reasonable

The actual diff changes only `vector_value`, at candidate kernel lines 98–101:

```c
fn vector_value(index: u16) f32 {
    const values: [*]f32 = @ptrcast([*]f32, &compact_bits);
    return values[index];
}
```

`compact_bits` remains a `u32` array (line 69). The new function performs no
numeric integer-to-float conversion, allocation, copy, store or arithmetic.
It requests a float load from the same 32-bit storage and element position.
The cast is inside a runtime function, not a top-level/comptime initializer.
There is no intentional new address offset or element-width mismatch.

The read happens in `complete_rows` (line 304), after `transport_finish`
(line 281) checks transport retirement, coverage and normal-or-zero validity
of every compact word. `finish_gather` (line 320) only enters row computation
when the sticky error count is zero. Compact writes are the unchanged reset
(line 264) and synchronous copy paths (lines 175, 228 and 255); the row loop
does not schedule another transport operation or write compact storage.
This materially reduces concurrent-write/stale-read concerns for the proposed
view. The lifetime is the existing module array, not a temporary buffer.

The manifest preserves the complete listed source inventory, initialized-object
inventory, ABI, geometry, fixture identity, execution policy and fault model.
All listed source files except the kernel have unchanged identities. Replacing
the new function with the old one reproduces the entire parent kernel text.
The manifest correctly retains `native_qualified: false`.

## Remaining CSL/compiler risks

- A raw `[*]f32` view carries no explicit array length. Every used compact index
  must remain inside the owner-specific `VECTOR_SIZE`; the existing exhaustive
  fixture/ELF admission supplies that evidence. The change adds no new bounds
  defense against post-admission static corruption, which the current policy
  already excludes.
- Host NumPy views are not a CSL language or compiler proof. I have not assumed
  C strict-aliasing rules either permit or forbid this CSL construct. The plan's
  cited address-preserving `@ptrcast` semantics support the intended address
  interpretation, but do not alone establish optimization behavior across the
  u32 copy and f32 read paths. No online documentation was fetched in this
  local-only review.
- The compiler may canonicalize both accessors to the same instructions, lower
  the new pointer less efficiently, or change placement/inlining elsewhere.
  Unchanged source arithmetic does not guarantee identical emitted arithmetic.
- Invalid float payloads remain invalid: a view does not sanitize NaNs,
  infinities or subnormals. The unchanged completed-vector check must continue
  to gate row evaluation. Signed-zero input canonicalization is unchanged.

These are qualification requirements, not evidence that the candidate fails.
Require a fresh all-owner compiled-memory/initializer audit, followed only when
authorized by the experiment sequence by the unchanged two-input exact output,
status, clock and actual receipt/ACK gates. Compare with both new-policy arms;
do not substitute the older checked-policy measurement as the sole control.

## Independent local checks

`test_view.py` passes five tests, with no skip, in the preserved
`tests-capture-v2` (0.642 s wall, exit 0):

1. Exact reversible one-function proposal and actual candidate relation.
2. All listed candidate source hashes plus unchanged initializer/ABI/policy
   inventories against the authenticated parent.
3. Host bit-view preservation for both signs, all 256 exponent fields and four
   mantissa samples; alias visibility for sequential integer writes.
4. All 1,000 owners' live indices and both frozen vector epochs:
   **2,519,340 term accesses**, with exact selected-bit equality and unchanged
   compact-to-global column correspondence.
5. Host admission rejection of negative and one-past-end synthetic indices.

These tests do not execute CSL, model generated instruction timing, or prove
arbitrary interleaving safety. `tests-capture-v1` is preserved: it exposed a
test-only assumption that q bits were in the initialization archive. The test
now reads and authenticates the separate existing `inputs.npz`; no fixture or
candidate was changed.

Test script SHA-256:
`6e2da878ecc0df0401ad6d46a97470e19567bba38528dff14821d60320b167e9`.
Successful capture result SHA-256:
`2c3542a6aabd1be2a01a42907903f90b1462c551f941a95d632416eff72bc26f`.

## Scientific interpretation

The old pair's `row-affine-result-v1.json` shows exactly 154 versus 171 cycles
per term plus 337 fixed cycles for both epochs and all owners. It explicitly
marks causation and candidate speedup unproven. This motivates a narrow
load-representation experiment; it does not predict that 17 cycles disappear.
A positive result would identify and repair implementation overhead under this
contract. It would establish neither a new sparse algorithm nor competitive
full-solver performance or publication readiness.
