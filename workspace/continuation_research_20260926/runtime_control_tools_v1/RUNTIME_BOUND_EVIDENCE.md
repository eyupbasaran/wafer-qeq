# Runtime-bound warning from actual prior native evidence

Draft 26 September 2026; no new runtime is admitted by this file.

The preserved `exact_gather_runtime_control_v1/runtime-v1/retrieved` session took
2,268.629 seconds for one 3,000-row Neumaier H. Its `output/capture.json` provides
the following decomposition:

- `launch(start)` returned in 0.000087 seconds. It did not wait for science.
- The first following `final_input_bits` read waited 1,189.123 seconds, including
  outstanding operator work and that three-word-per-PE read.
- Eight full-vector samples at individual PEs took roughly 858.8 seconds total.
- Each all-1,000-PE CSR prefix read of 16 words took 23.2–24.3 seconds.
- All-1,000-PE four-word row-pointer reads took approximately 7 seconds.

Consequently the original 2,268-second total is not all operator work, and two
operators cannot simply be predicted as twice that total. More importantly, the
new full-static-readback protocol replaces 16-word prefixes with 1,327 words per
PE for values and columns, both before and after science. Linear extrapolation
of those four transfers alone is about 7,700 seconds. This extrapolation is not
a measurement of the new implementation, but it is enough to reject a confident
claim that a 2,400- or 5,400-second cap will finish the full declared capture.
Sparse descriptor and mask readbacks add further traffic.

The estimate suggests roughly 10,000 seconds for the dense arm including two
operator applications, before uncertainty and sparse-specific work. Increasing
both arms to that bound may exceed the remaining research window. Reducing the
capture changes its evidence contract and must be explicit before any launch.

Initial matrix identity already has a separate exact all-image ELF initializer
proof. One possible prospective alternative is to rely on that proof and the
reviewed immutable-matrix/no-host-CSR-write lifecycle, while retaining complete
dynamic input/output, status, clock and transport diagnostics. It would no longer
claim exact before-and-after raw matrix readback. This is an evidence-design
decision, not permission to silently remove a failing check or retroactively
change a launched operation.

## Prospective resolution, before either runtime launch

Root chose fresh harness v2: 16-word static prefixes, complete dynamic state,
all 6,000 outputs, full row pointers and owner tags, and the unchanged all-image
ELF initializer proof. Full runtime CSR/metadata persistence is explicitly false.
The authenticated immutable-source/write-ownership model is retained; arbitrary
unobserved SRAM corruption is outside this fault model. This is a qualification
wall-time reduction, not a measured device performance improvement.

The frozen same-arm limits are 5,400 seconds for the SDK process, 5,580 seconds
for its supervisor, and 5,640 seconds for the outer supervisor, plus 180 seconds
for publication. The prospective dense estimate is about 2 x 1,189 + 350 seconds;
sparse setup/validation can add considerable time. This estimate is uncertain,
so 5,400 seconds provides headroom; it does not guarantee completion. A timeout
must be reported as a bounded incomplete experiment, never as nonconvergence or
deadlock. The deadline remains 19:00 UTC; no after-launch bound extension or
automatic retry is permitted. No runtime was launched by the adapter author.
