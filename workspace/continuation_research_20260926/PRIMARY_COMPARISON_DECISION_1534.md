# Primary operator comparison: prospective selection

26 September 2026, approximately 15:34 Europe/Istanbul. No native operator
runtime has been launched in this window, and no timing from the new candidates
has been observed.

The first runtime pair will use the checked natural-CSL arithmetic variants in
`operator_source_v1/natural_arithmetic_preview_v1/candidate-v1`. Dense and sparse
arms retain the same matrix, ownership, two changing vectors, Neumaier row order,
checks, output ABI and timing boundaries. Their ordinary typed FP32 add/multiply
helpers replace repeated explicit scalar DSR loads. The compiler's emitted
arithmetic is not assumed equivalent: all 6,000 native output words must match
the unchanged independent oracle exactly before any timing is accepted.

Source inspection counts 14 explicit DSR reload calls per matrix term in the
previous version, or 35,288,760 across two H applications. This is a source-level
overhead count, not a measured instruction count or predicted speedup. It is a
reason to improve baseline quality before comparing communication mechanisms.
The technique itself is established and supplies no novelty claim.

The previous sources, compiled images and prepared runtime package remain
preserved. Their runtimes are deferred, not silently substituted or reported as
executed. They may serve as later arithmetic ablations or a mismatch diagnostic.

Both primary arms use the v2 host readback protocol: exhaustive compiled
initializer verification, all dynamic outputs and status, and declared static
prefix readbacks before and after execution. Unread SRAM tails are not claimed
to have been verified. The runtime cap is prospectively identical: 5,400 seconds
per arm, with 5,580-second supervisor and 5,640-second outer bounds plus a
180-second publication margin. Admission must fit the 19:00 UTC deadline.

A successful result here establishes only these two complete operator calls on
one 3,000-row system. It does not establish accepted full-solver speedup, superiority
to the SDK 2-D implementation, hardware speed, general numerical equivalence or
publication readiness.
