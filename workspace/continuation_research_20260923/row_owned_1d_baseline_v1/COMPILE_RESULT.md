# Complete-row baseline: native compilation passed

One compile completed successfully in 383.625 host seconds; full retrieval took 421.546 seconds. These are operational durations, not device-performance measurements.

Receipt: `9299a5ad7230ff95c1f87522754f053126683a254948fc255a9509eaf5c66d55`. Candidate: `3f75ffd76a38a3afec74a645707a559e56523c1ccf3d204736199daa55a6ac98`. Evidence and exact acknowledgement are preserved in `compile_control_v2`. All 2,039 retrieved files passed custody verification. No simulator or scientific runtime executed.

All 1,000 compute ELF images passed the complete three-array CSR initializer check. Every represented coefficient and index was retained. The matrix has 3,000 rows and 1,259,670 stored entries, with three complete rows per PE and a replicated 3,000-entry input vector.

| Static footprint measure | Bytes |
|---|---:|
| Minimum compute-PE allocated end |31,472|
| Maximum compute-PE allocated end |31,744|
| Maximum across compute and I/O images |35,952|
| Required ceiling after safety reserve |48,128|
| Worst compute-PE remaining space below that ceiling |16,384|

The overall maximum belongs to west I/O images; it is not the compute-kernel footprint. Values describe linked static allocation, not a measured stack high-water mark or complete resident-solver fit.

This establishes that the current full matrix fits a straightforward complete-row operator with vector replication. A claim that this particular input inherently requires 2D matrix distribution is therefore unsupported. It does not establish runtime placement, numerical correctness, performance, scaling or fit of the full solver.

Exact acknowledgement found no live compiler/linker/container/simulator process. All guarded jobs were received, shutdown was cancelled, and the VM remains on. Next operation: one frozen saved-q55 accuracy test after driver/auditor review, with sampled gather readback and explicit limits on persistence claims.
