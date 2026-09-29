# Independent actual native rowscratch result

The adapted native baseline passes the narrow first/repeated-use qualification on the exact192-row,7,180-entry H32 principal matrix. One compile and one simulator session completed. All four s/t/s/t calls return192 valid output values:768 exact-dyadic gamma34 checks, with every initial/final matrix echo, before/after input echo and initial sentinel correct. No host reset of y occurs between calls. Repeated s and t outputs each have zero bit differences; repetition equality is a reported observation, not a relaxed replacement for the numerical bound.

| Input | Maximum absolute error | Maximum error / fixed bound |
|---|---:|---:|
| s, both calls | 1.7475268220046303e-5 | 0.08043631061994405 |
| t, both calls | 1.2684154753417332e-5 | 0.05139001179142226 |

The independent audit authenticates111 returned files, the110,300-byte reviewed package, all16 packaged components, the unchanged exact native fixture and its prior independent source-coordinate/dyadic-reference audit. It checks31 raw records /66,368 staging words,50 ordered SDK operations and108 host-only stage markers. Native16 upper staging words were allzero in this capture; acceptance masks those unspecified upper16 bits and compares every lower16 bit.

Compilation and runtime ended with exit0, no watchdog, trace/log threshold, monitor or termination errors. Trace inventory is empty. Host orchestration durations were7.726 and65.577 seconds; these are not measured kernel cycle times. No timing buffer was read.

The pre-runtime static gate contains34 images; the final audit also parses the three generated coordinate/default/memcpy-route images. Compute code images are shared across the64 requested PEs, so image count is not PE count. The maximum compute static low-memory end is17,328 bytes. Every192 output position is checked on each call independently of ELF coordinate interpretation. Stored static bounds do not certify dynamic stack or full-solver memory fit; generated initialization/configuration images are distinguished from application allocations.

Five local synthetic/mock negative-control tests passed before the sole actual audit. They cover incomplete/error/stop/order/raw records, corrupted native16/value/input echoes, exact bound boundary, NaN/Inf/subnormal rejection and duplicate host-stage markers. No driver numerical validator, compiler, simulator, scientific solver or SSH was invoked by this auditor.

Auditor SHA256: `f9ca2bc2123a3896275a1201efde54c3ad6dc5fe961af958a40018053febe6df`.
Package SHA256: `b3e64888cd0fb0d9cdc1e37a833dfd37d87eb6d362ec9b6ddf4324370df8c4f3`.

This result qualifies a locally adapted SDK-derived SpMV baseline on a matrix slice. The row-copy workaround cost belongs in any later comparison. It establishes no stock-code equivalence, fullwater execution, complete QEq result, speedup, physical-memory alignment explanation or general publication claim. The appropriate next gate is a separately reviewed common-boundary timing wrapper, with the unchanged native arithmetic and row-copy cost included.
