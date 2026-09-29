# Actual candidate compile-readiness review

Decision: **GO for compile-only**, not runtime admission or performance promotion.

Reviewed `candidate-v1/sparse/kernel.diff`, the actual sparse source, the dense
diff, the `derive.py` RANGE_HELPERS text and the declared `PLAN.md` fault model.

Exact reviewed identities:

| Object | SHA-256 |
| --- | --- |
| Sparse kernel | `3e43b2c4fc62cc156bb8b42866ad7f36917f2249295cd71e30695f96d5606b73` |
| Sparse manifest | `5644f33dafcd8c440eda0060fc3b00236daff963e2803eb14c5b23c99633bc18` |
| Dense kernel | `29b5491fbb5d6999825bc4b9df44246a67334cdf0e4257f305dd0298c14ae856` |
| Dense manifest | `b9a8ccd573dca43f89d588d89d67fba4858eb7baf3fe98af7da8c85b3fccfa57` |

The actual range helper checks `start < VECTOR_SIZE` before subtracting start,
then checks `count <= VECTOR_SIZE - start`. Its caller retains positive count and
`count <= ROW`. These conditions are equivalent to the independent model's
range bounds. `take == 32` implies offset zero, so the candidate's direct
`0xffffffff` branch equals the independent helper's shifted full mask. The
conditional excludes evaluating the shift-by-32 expression. CSL compilation
remains necessary; no compiler behavior is claimed by host tests.

Both store calls have the required pointer identity:

- `scatter_own_band`: `&compact_bits, VECTOR_SIZE, 0, true`.
- `scatter_packet`: `&compact_bits, VECTOR_SIZE, 0, true`.

Other `copy_group` calls are forwarding/initial packing with `is_store=false`.
The two store helpers execute from `stage_task` after the guard requires both
streams retired and neither in flight. `copy_run` uses a synchronous `@mov32`
without async options. No task activation or async launch occurs between range
preflight, payload copy and bitmap commit. Bitmap mutations elsewhere are the
existing per-H reset. These source checks preserve the existing serialization
assumption; they do not constitute a new scheduler/liveness proof.

`transport_finish` retains its full coverage and regularity scan. `finish_gather`
calls it before the `status[2] == 0` row-computation gate. The sparse diff changes
only the intended static setup/CSR checks and store validity path; the dense diff
changes only its matching static CSR check. Per-copy invalid values can propagate
before final rejection, as documented in `REVIEW.md` and the new fault model.

No source-level blocker was found. The nine independent host tests passed,
including all 1,000 actual owner store plans. Fresh successful compilation,
all-owner initialized-object and memory-fit audit, exact custody, and unchanged
all-output/runtime acceptance are still required. The complete new-policy dense
and sparse pair is needed for a matched comparison.
