# Instrumented naive-Hp runtime v2: narrow readback

The user-approved diagnostic omits the eight optional complete vector replicas
from preserved runtime_v1. There are exactly19 D2H reads and640,000 widened wire
bytes: initial/final CSR prefixes, all1,000 PE protocol/input/output words,
prepared echoes, the original root timing and eight local profile timestamps on
every PE. Three H2D transfers remain32,000 bytes. Raw wire stays preserved.

This does not prove complete vector replication or complete resident-matrix
persistence. Full3,000-word output comparison with the independent naive FP32
oracle tests the inputs actually used by each row computation. All existing
source-side validation and counters remain present. A projected-product budget
failure remains visible independently of implementation correctness.

Runtime bounds are2400 seconds SDK,2580 runner,2640 outer, with180 publication
reservation and the fixed19:00UTC absolute deadline. No automatic retry is
permitted. The source-only adapters do not launch or create controls until the
actual profiling compile receipt and ACK are admitted. This follows actual
closed CHO ABI6 custody; its exact new control path remains deferred.

The final result must distinguish an authenticated instrumented diagnostic from
an accepted solve or an uninstrumented speedup. Cross-PE absolute clock alignment
and sums of separate phase maxima are not assumed.
