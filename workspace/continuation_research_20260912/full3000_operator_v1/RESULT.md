# Full3000 shared operator: compilation complete, numerical execution pending

12 September 2026. The ordinary SDK-derived SpMV and canonical Kahan H paths
now share one native module on the full40x25 geometry. The rectangular row-to-
column ownership transfer is integrated. The combined operator compiled and all
1,000 stored compute ELF images were retrieved and checked locally. No simulator
session, H product or full QEq solve was executed in this unit.

## Main finding: very limited static memory headroom

The largest stored compute image ends at48,320 bytes, leaving832 bytes below the
49,152-byte low-SRAM limit. The smallest ends at46,368 bytes. For a maximum image:

| Section | Bytes |
|---|---:|
| Code (`.text`) | 27,248 |
| Uninitialized working storage (`.bss`) | 19,504 |
| Other initialized data | 532 |
| Task table | 1,024 |
| Alignment gap | 12 |
| Static image end | **48,320** |

This is an important constraint on the implementation plan. The proposed full-
solver observation arrays alone need4,952 additional bytes, exceeding the832-byte
headroom by4,120 bytes before any solver code or additional state. Adding those
arrays to this unchanged harness cannot fit. The earlier24,000-byte named-data
proposal was not a compiled total; code and imported state consume substantial
memory. This result does not prove the full solver is impossible to fit after
restructuring. It also does not certify dynamic stack/spill safety or runtime
materialization.

## Completed work

- Shared ordinary/Kahan task dispatch, three-phase rectangular ownership
  transfer, 25-way Kahan gather, 241/121-word carry/return and corrected tags.
- Ordinary arithmetic association retained; reviewed row-TX scratch repair
  included. Obsolete Neumaier and large history buffers were not carried over.
- Exact full-frame input packing:1,259,670 coefficients, capacities2165/75/120,
  coordinate/value bit equality and wire round trips verified. Input-only archive
  contains chi and a distinct signed-dyadic probe, with no expected H outputs.
- Ten source tests, three guard-handoff regressions, ten synthetic protocol
  checks and four fake-SDK driver tests passed. These are engineering tests,
  not native numerical results.
- One successful compiler invocation in compile-v3 took607.70 seconds. This
  is host compilation time, not an H-operation latency. No compiler error was
  reported. The local audit authenticated1,039 returned files, replayed the
  stored-image inspection and independently cross-checked the low-section end
  of all1,000 compute images.

## Preserved failures

Compile-v1 reached its600-second bound and terminated with return143; the group
was confirmed empty. Its return archive then exceeded512MiB because temporary
LLVM/object files had been included. The21 required source/log/metadata files
were recovered read-only, and3,897 temporary files were hashed and retained on
the VM. No old file was removed. The attempt remains a failure.

Compile-v2 failed before namespace creation or compiler invocation because the
launcher confused an autostop arming intent with an already-issued OS poweroff.
The guard itself correctly blocked poweroff. The corrected launcher checks the
actual terminal phase, and its handoff behavior was tested locally.

Compile-v3 used exactly the same CSL source as v1, a1,200-second compile bound,
and a return archive that excludes temporary compiler products while retaining
their inventory. Sources, linked ELFs and diagnostics were retrieved without
cleanup. Its retrieval receipt is
`158a15f4bc031ef75dc002769e6dd0f3be9670110da38613f43eab3abb3960bf`.

## Updated next steps

1. Finish and independently review the numerical oracle and bounded runtime-only
   launch for the already-compiled operator. Use the fixed four-call mixed-mode
   sequence and the prospective rules in `NUMERICAL_GATE.md`. The prepared driver
   currently certifies protocol only; no runtime has been launched.
2. Revise the full-solver memory design using the measured code/data breakdown.
   Examine the diagnostic wrapper's code and storage separately from essential
   operator state. Compare bounded checkpoint readback with resident histories,
   and inspect safe ordinary/Kahan scratch reuse. Any paged validation must
   expose host pauses in its measurement scope. No saving is assumed in advance.
3. Implement resident PCG only against an explicit compiled memory budget, then
   require the unchanged independent represented-system endpoint tests. A correct
   complete solve and a matched paid-work baseline remain necessary before
   claiming a performance improvement.

There is no new speedup, accepted QEq endpoint, or publication-quality result
from this unit. The concrete advance is a compiled full-size shared operator
and a measured constraint that changes the next implementation decision.

All required returned evidence was acknowledged to the VM guard. No experimental
job from this unit remains active. The VM was not shut down. Automatic poweroff
remains blocked until the actual AWS shutdown behavior is verified as Stop.

Evidence: `compile-v3/result.json`, `compile-v3/retrieved/memory.json`,
`compile-audit-v1/result.json`, `input-v1/manifest.json`, and the separate local
test launch/result directories. All previous experiment and document versions
remain preserved.
