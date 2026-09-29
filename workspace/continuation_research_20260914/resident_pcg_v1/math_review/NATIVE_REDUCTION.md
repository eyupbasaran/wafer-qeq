# Native ADD association on the qualified 40x25 rectangle

The inspected source establishes this ordering for each independent packet lane:

`row[y] = (((local[y,39] + local[y,0]) + local[y,1]) + ... + local[y,38])`

`global = (((row[24] + row[0]) + row[1]) + ... + row[23])`

Every addition rounds separately to binary32. The accumulator starts with the
receiver's existing own value. There is **no implicit positive-zero addition**.
The last PE receives all peers; intermediate PEs forward their data without
partially summing it. Broadcast copies the bottom-right result without arithmetic.

This is not the usual left-to-right fold ending with the rightmost own value.
The distinction changes cancellation cases and is covered by tests. The complete
reduction uses 25*39+24=999 additions; maximum arithmetic path depth is63 after
the supplied local contribution. The caller's two local3 additions are separate.

## Source basis

- `allreduce()` binds x to the caller's in_tensor and selects ROW,COL,BCAST,DONE.
- `reduce()` binds mem_x_buf_dsd directly to x without clearing it.
- `f_send_data()` loads that same memory as both destination and src0; ADD uses
  one `@fadds` per incoming peer packet. Counts are width-1, then height-1.
- `rowReduce_configure()` clears the current switch position, enables west-to-east
  forwarding and permits the next sender's RAMP input only after switch advance.
  Thus the receiver sees columns0..38 in order. Column routing repeats the same
  construction north-to-south, producing row arrivals0..23.
- Layout get_params identifies last_px=width-1 and last_py=height-1. The top-level
  layout asserts25rows/40columns and passes those dimensions into this module.
- Broadcast uses `@mov32`. The root wrapper hook must return immediately for a
  pilot collective; the outer source/protocol audit authenticates that guarantee.

All1143lines of the PE module and the complete small module layout were reviewed.
The top-level parameter and rectangle bindings were reviewed; its1000generated
matrix-initialization blocks are outside this arithmetic-order derivation.

`native_reduce_model.py` pins the exact PE module, module layout and candidate-v1
top-level layout by SHA-256. It deliberately does not authenticate a changing
kernel, compiled image, callback lifetime, ownership or transfers. Those remain
mandatory outer checks. Call `authenticate_sources(source_root)` before using
the adapter in a real evidence audit.

## Numerical scope

`native_reduce_words` implements each binary32 addition with exact Python integer
arithmetic and round-to-nearest, ties-to-even. It accepts normal numbers and
signed zero, rejecting nonzero subnormal inputs/results and overflow. This is
an explicit supported arithmetic domain, not a simulation of undocumented
flush-to-zero behavior. A failed or unsupported model cannot become a PASS.

`native_reduce(float32[1000])` returns `numpy.float32` for the existing trace
checker; NumPy only packs/unpacks words. It never uses `np.sum` or wider-precision
floating-point accumulation. Physical flat order is index=40*y+x.

The same source's MAX path starts from the receiver's real own value and applies
`@fmaxs`; it does not insert zero. Therefore finite negative terminal reason
values remain negative, as required by the MAX(reason),MAX(-reason) consensus.
NaN behavior is not relied upon.

These are source-derived arithmetic-model tests. They do not prove compilation,
runtime delivery order under an incorrect route configuration, instruction-mode
setup, or simulator liveness. Real captured outputs must still match the model.
