# Gate D planar `mem4d_dsd` compiler probe

This isolated two-PE probe answers one narrow SDK 2.10 question without
modifying any frozen Gate C source or Gate D experiment source: can a rebased
planar `mem4d_dsd` select two disjoint 15-word RHS rows from the conventional
`[S(105), T(105)]` vector and participate directly in a single 30-word
`@mov32` to or from the WSE-3 fabric?

PE 0 rebases the memory DSD at planar row 3 and sends it east through one
extent-30 `fabout_dsd`. PE 1 receives through one extent-30 `fabin_dsd` into
the same memory DSD rebased at planar row 5. The host checks raw `u32` bits,
including negative zero and a NaN payload, and requires that only the two
destination rows change. This is a compiler/semantic probe, not a performance
measurement.

`layout.csl`/`pe.csl` exercise direct memory-DSD/fabric-DSD operands.
`layout_explicit_dsr.csl`/`pe_explicit_dsr.csl` exercise the same operation
after loading the memory and fabric DSDs into fixed send DSR 2 and receive DSR
3, matching the resource form used by the frozen M3 exchange implementation.
`layout_bidirectional.csl`/`pe_bidirectional.csl` additionally issue one send
and one receive concurrently on each PE, using disjoint XDSR/SR resources for
the two live planar DSDs. `run_bidirectional.py` requires both directions to
preserve the complete raw-bit payload and planar destination layout.
