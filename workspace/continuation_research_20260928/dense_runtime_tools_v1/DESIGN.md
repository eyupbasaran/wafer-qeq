# Future ABI27 dense outer adapter: source-only design

Root accepted this design on 28 September. It grants no future window or run.
There is no current operation record, binding, intent, payload or transport.

The shortest reviewed reuse path is the original dense-capable
`continuation_research_20260926/runtime_control_tools_v2`, with later safety fixes.
No ABI29/30 rewrite layer, policy selector, 35-PE geometry or 85-read grammar is
needed. Historical module globals must not become implicit runtime authority.

## Source boundaries

- `scientific/` retains the validated 2,047-file ABI27 payload, including all
  1,004 source and 1,018 build files. Driver execution stays at
  `scientific/portable/driver.py`; its `import contract` resolves the frozen
  portable contract. Only chi/B is uploaded, once, with one cold start.
- The closed outer envelope contains the reviewed supervisor, process/ELF
  helpers, filesystem reader, ABI27 metadata validator, provenance wrapper,
  future-operation policy and externally authenticated metadata-only records.
  It includes no endpoint/raw auditor, legacy oracle, numerical reference or
  supplied solution. Source/build/input bytes stay unchanged.
- Local preparation verifies all 15 producer sources plus the assembler and
  portable freeze using the authenticated filesystem reader. Remote validation
  checks actual packaged blobs against the root-frozen binding/admission and
  manifest; it neither ships these local numerical producers nor substitutes
  identity metadata for the local producer-byte check.
- Any reused low-level function is selected explicitly from authenticated
  source without running its historical main function or retaining an old
  boot/deadline default. All future transport calls remain root-owned.

## Authority and limits

An explicit, independently SHA-pinned future operation record supplies the
user-authorization reference, not-before/deadline epochs, observed boot, IPv4,
fresh job/namespace, exact admission/binding identity and runtime duration.
There is no default calendar, host boot or runtime duration. Missing, stale or
insufficient authorization fails before a preparation write or transport.
The same historical record can identify post-deadline retrieval/ACK recovery;
that never authorizes another science launch.

`window.py` derives every timing layer from that explicit runtime duration.
The proposed conservative reserve is runtime plus 1,635 seconds: launch 180,
bootstrap preflight 180, outer wait runtime+360, fallback termination 45,
guard finish 30, publication 180, retrieval 240, ACK 120 and local safety 300.
The runner's runtime+300 allowance includes its own command cleanup and
setup/postchecks. Publication uses `min(180, remaining)` and the remote
preflight has its own timer. These are resource bounds, not predictions that
a solve or every failure recovery will complete. An inherited bootstrap timeout
can leave failure evidence and an active guard without a normal receipt.

Fallback termination uses one shared 45-second deadline, starting before helper
import. Its alarm initially raises an ordinary exception outside the helper;
after authenticated import it raises that helper's dedicated
`BootstrapTerminationDeadline` class. The helper propagates this exception
through its three broad handlers to the existing bootstrap failure recorder.
The alarm is not reset between the two owned groups. Ordinary TERM/KILL/reap
behavior is unchanged. Expiry does not establish termination or allow ACK;
root-owned observation of the exact recorded process identities is required.
No new hard-exit path was added.

Keep the existing 16 MiB trace/host-log and 1 MiB simulator-log limits, package
and evidence size/count caps, known-process termination checks, final fatal
scan, immutable input census, trace inventory and pre/post ELF checks. Full
1000-owner static proof remains distinct from prefix-only loaded CSR readback.
Numeric cap/error outcomes remain recorded nonacceptance, with no automatic
retry, cleanup, source change, threshold change or physical hardware execution.

The 1 MiB simulator-log cap applies to the aggregate of the three permitted
locations: `sim.log`, `scientific/sim.log` and `scientific/build/sim.log`.
Bounded namespace discovery rejects unexpected log locations and links. New
permitted logs are inspected before a scan returns; fatal records retain their
relative path. This does not depend on an unverified SDK log-location assumption.

## Reviewed inheritance pins

| Source | SHA-256 |
| --- | --- |
| Runtime base adapter | `8de3276a22b9ccb0e294b92c626b00e0784b4ae1fab580c25c26a35ff464fb8b` |
| Dense runtime base supervisor | `bd29d0ae7872785b2a526656355bc9b8ca278b3fbe83e7ba4a456f884a68f4fc` |
| Low-level control v1 | `01ef65f544101119c9c877e20f67000a0c50d8bec3768b9c92de920ba5300dfa` |
| Bootstrap v1 | `2918037c9204842ce9c7b477ed5bd82117498caf3a268f0c40c75e5968264de5` |
| ACK producer | `2ae0ce36aeba73a26b9c21173343b39e7c55da9a5782ebfdefff4c3f9268ffc2` |
| Fatal-aware process support | `b40e8af2863fe3e35356f55e98d291e786228312bb3e25ae37739d11c78ac3a7` |
| Adapted aggregate-log/cooperative-timeout helper | `6fc94275189a1a6b2623d43df3e45a186ea3f0e7c0228bd18f4ff793f4d2b1ef` |
| ELF gate | `49df3b3eaf1e47b7933bd6ad32165ce3614421e932f6b7c0f27b308e6accfa21` |
| ABI27 metadata validator | `fc1300ae26e16fc2dafb785efa271e0c507562411d63da25a2c004b5cff83f46` |
| Actual compile admission | `b03119a35a18662d3266cf237ad3048d60cbfb104b73fcbfa7eb1bc190bd0ef6` |

The filesystem reader is pinned at
`d15fc55f563180a4e4fbd7fa09ee814c9159351d8ed49f86f339d4488b3916b6`
after independent source review. Its 33 Windows synthetic tests passed; Linux
execution remains unverified. No unpinned helper executes while authoring or in
a future operation. Production source testing and source review establish no
actual future authorization, package validity, SDK execution or native solve.
