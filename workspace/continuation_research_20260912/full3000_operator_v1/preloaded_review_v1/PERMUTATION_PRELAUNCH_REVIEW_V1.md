# Independent permutation prelaunch review

The reviewed compile-only candidate has no identified prelaunch blocker. This
review does not establish compiled memory savings or numerical correctness.

Reviewed frozen files include `partition_candidate_v1/generate.py`, its tests,
`permutation_compile_once.py`, `permutation_compile_remote.py`, and
`permutation_storage_v1/{input_gate.py,elf_initializers.py,test_compile.py}`.
The actual semantic gate and six-test bounded capture pass.

- The candidate applies the same bijection to both matrix axes and to both
  existing vector inputs. The probe retains its original-label values.
- Two separately implemented packed decoders recover all 1,259,670 original
  coordinates and FP32 coefficient bits. The semantic gate checks 6,000 vector
  bits and all 240,663 inactive padding words, including signed-zero padding.
- The nine non-data source files match the authenticated initialized baseline,
  with one exact reversible kernel assertion change from Z=2165 to Z=1380.
  All 1,000 new tile modules are regenerated and compared in full, including
  row/column maps and counts. Arithmetic, callbacks and communication source
  remain unchanged. The shape and column/row capacities remain 40x25, 75/120.
- The new ELF inspector's object parsing and symbol normalization are
  byte-identical to the reviewed storage-v2 implementation. Its delta changes
  the two Z extents, exact input identity, manifest labels and total counts,
  and adds exact seed/capacity checks. It retains object-size, writable
  PROGBITS, file-backed PT_LOAD, SRAM range, non-overlap, duplicate-alias,
  full-payload and individual-array checks.
- The launcher replays the prior completed ordinary runtime and independent
  numerical audit, freezes a new source-only compile package, and requests one
  transport and one bounded compiler invocation. It invokes no simulator.
  Guard handoff begins the new job before acknowledging the prior job and does
  not acknowledge or arm shutdown for the current job.

Key identities:

| Artifact | SHA-256 |
| --- | --- |
| Candidate generator | `6ddd7aec9a9adf086dbe1c6f027cd3f43be7624d0dccc32a365db2f86dd64e48` |
| Candidate initializer manifest | `fcc696afa724f19dcbfde95ddbb837c80ac807be5b427212f459a016cb632f1d` |
| Candidate input archive | `9e4e6fe842575d665a076c1224c48be7384d39d6e978bddf968ad860f76b0da1` |
| Input semantic gate | `cbfd42e20f41087afb4fe5a107e91746df9549dda5f2c5c0fc0a4b628e579725` |
| Candidate ELF inspector | `6449883002fa1cc65fe4020e84e04b8c7ed9fee22a6371fd48c8ebd72c859dd4` |
| Compile launcher | `b85e3f32620e1009255780c6e59148fc2f9b127c1907c8ffab91dacbc9b946bd` |
| Remote runner | `8aed105b3a4065ab02ef8b6646393ae5e73661d8ff63ec66254c485d208fe690` |

The 4,710-byte-per-PE reduction is exact declared storage arithmetic, pending
linked verification. A symmetric permutation can change floating-point
summation order and actual traffic. Subsequent numerical qualification must
use the new input identity and correct inverse output permutation. This is an
exploratory standard permutation baseline, not a new partitioning method.
