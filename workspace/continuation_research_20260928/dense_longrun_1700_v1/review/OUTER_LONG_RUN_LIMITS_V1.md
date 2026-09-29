# ABI27 long-run outer integration: source-only review

Scope: existing dense3000 ABI27 sources and reviewed outer adapter, for the
user-extended deadline of 29 September 2026, 14:00 UTC. Root owns preparation,
current VM observations and any launch. No actual package, trust document,
window, SDK call or remote operation was created or invoked by this reviewer.

**No additional source-level long-run blocker was identified.** The mapping and
trust builder has a separate review pending. This is not a solve-completion
prediction or a replacement for actual package/resource verification.

## Time and lifecycle

The frozen adapter is `0108d324782116a5b22d3e806cfa15d69e53953db94f0b354e60eafe2d3e9dd6`;
its process helper is `6fc94275189a1a6b2623d43df3e45a186ea3f0e7c0228bd18f4ff793f4d2b1ef`.
The inherited 5,400-second duration, old boot/date globals and old alarm are
replaced or excluded by exact source selection. The portable driver contains
no additional host time limit. Unknown internal SDK limits have not been
qualified by an actual long run.

For explicitly selected runtime R, the reserve remains R + 1,635 seconds.
Local launch and remote arrival both check it. This is a repeated remaining-time
check, not a requirement to spend twice that reserve. Arrival must precede:

| Runtime R | Latest remote arrival, 28 September UTC |
| --- | --- |
| 15 hours | strictly before 22:32:45 |
| 16 hours | strictly before 21:32:45 |
| 17 hours | strictly before 20:32:45 |

The fixed 180-second bootstrap preflight/transport, 240-second retrieval and
120-second ACK limits remain real constraints. Runner and outer wait derive
from R. The single shared 45-second fallback remains cooperative and may leave
termination unresolved; failure evidence must be preserved and exact owner
identities observed. An uncertain launch must not be retried. Detachment means
SSH need not stay connected throughout the scientific run.

## Log, payload and memory limits

Progress prints once per minute. The portable driver emits a fixed set of API
events; the native controller's QFP events are root-only and bounded by the
400-H / 200-update caps, rather than the elapsed hours or all 1,000 PEs.
No source-volume reason to exceed the unchanged 8 MiB bootstrap, 16 MiB host
or aggregate 1 MiB simulator-log limits was found. Unexpected log placement or
growth still fails closed. All three supported simulator-log locations receive
the final scan.

The admitted scientific inventory is 2,047 files and 179,995,052 bytes before
the small outer envelope, below the 256 MiB unpacked cap. This metadata sum
does not prove actual packaging. Root must verify the consumed bytes, the
192 MiB compressed cap, the 256 MiB streamed-source cap and local memory needed
for cached files plus archive/base64 copies. Return evidence remains bounded
at 512 MiB before compression. No iteration-history archive is accumulated.

Historical dense two-H evidence provides a practical scale reference only:
37,100,688-byte package / 27.703-second launch; 38,289,881-byte returned archive /
22.656-second retrieval; sim.log 102,958 bytes; runtime.stdout 254,292 bytes;
bootstrap.stdout 4,888 bytes over a 2,200-second runtime. The sampled final
process-group RSS was about 719 MB. These are preserved observations from
`continuation_research_20260926/dense_natural_runtime_v1`, not measurements of
the new full-solve operation. Current VM headroom must pass the existing
4 GiB available-memory / 2 GiB free-disk gate; no resize or cleanup is assumed.

## Conditions root still must satisfy

Verify the actual deterministic mapping/trust, unchanged scientific bytes,
fresh window and namespace, current boot/all-job/guard state, and full reserve
on arrival. Maintain the fixed five simulator threads and unchanged numerical
gates. Full compiled CSR proof remains distinct from prefix-only runtime
readback. The 400-H/200-update caps are algorithmic limits, not a promise that a
wall-clock budget reaches them. Receipt/ACK, raw arithmetic and independent
terminal endpoint acceptance are all still required after a real run.
