# ABI27 contract review before future admission

Independent source-only review, 28 September 2026. No reference recomputation,
solver, candidate edit, SDK, actual admission publication or remote operation.
The new admission producer is reviewed separately when available.

## Existing semantics

The preserved dense program solves the exact 3,000-row frame997 problem on
40x25 PEs with three entries per owner. Both Hp and Hq use the same serial-row,
increasing-geometric-column FP32 Neumaier operation. This is neither the ABI30
parallel SDK compensated kernel nor its selective policy.

No endpoint-operand mismatch was found. The source saves pre-checkpoint q in
snapshot words3:6, projects q twice in phases20/21, then phase31 starts Hq from
the projected q. The auditor binds `input_bits` to the final terminal q and
`output_bits` to the raw Hq snapshot. First Hp is replayed using separately
captured actual firstp at snapshot words9:12. Exact Neumaier replay is checked
for firstHp and finalHq; intermediate H calls are not replayed. Final gradient
and residual checks are conditional on observed Hq and captured division words.
Division/sqrt accuracy and a complete trajectory theorem remain unproved.

The independent endpoint uses authenticated original H32/chi and an existing
FP64 KKT reference. Loading that reference checks its saved equation; it does
not solve again. The geometric permutation replaces the legacy ownership.
The imported oracle module defines a local Neumaier product routine; its old
q48/q55 fixture construction is not called by the endpoint path.

## Portable scope: do not copy ABI30 assumptions

- Dense plan: 28 D2H operations: 7 initial, 1 prepared, 20 final. It addresses
  20 distinct arrays plus the `start` RPC function on 1,000 owners.
- Only `pilot_input_bits` (6,000 chi/B words) is uploaded; q starts at zero.
- The successful portable result does **not** contain
  `runtime_sessions_requested`; it reports one constructor/load/run/H2D/launch/
  stop through its counters. The outer owned process record must supply the
  runtime-session census. Adding an ABI30 required-field check unchanged would
  reject this actual frozen driver's success output.
- CSR values/columns readback covers only the first16 slots per PE. Row pointers
  and owner tags are complete. Full CSR persistence and unread-tail observation
  flags must remain false even if the static ELF proof checked all4,000 matrix/
  tag objects. Static initialization does not become loaded full-tree readback.
- Widened u16 wire upper bits are intentionally ignored by the decoder and
  preserved in raw archives. The existing mock driver explicitly poisons them
  with0xa5a50000. Do not import ABI30's zero-upper-half policy. Raw custody must
  preserve all bytes; numerical equality uses the decoded low16 values.
- Actual RPC entries for `csr_values`, `precheck_result`, `ready_result` and
  `done_result` are f32 pointers, while host capture stores their bits in u32.
  The export join must check correct names/types/widths and declared extents,
  rather than require every u4 capture to have a u32 RPC pointer type.

## Acceptance and custody boundaries

`PASS_LOCAL_RAW_ABI27_AUDIT_PENDING_NATIVE_CUSTODY` is not solver acceptance.
The raw audit can legitimately preserve a completed cap/nonaccepted endpoint.
A release must separately require
`numerical.online_and_independent_endpoint_pass is True`, reason1 and the
unchanged endpoint gates, together with full actual source/build/admission,
raw archives, receipt, exact captured ACK, fatal-log and owned-process joins.

The portable preflight accepts an externally supplied admission SHA and checks
the entire actual build inventory. Its checks are not a substitute for a
trusted admission producer: the outer layer must bind the fresh producer's
identity, all static-proof producer/result identities and the actual successful
compile/ACK. The raw auditor's FREEZE file must also be externally pinned along
with contract/driver/raw/endpoint sources, not treated as self-authenticating.

The cold root interval starts before the cold BOOT broadcast and ends before
the terminal consensus broadcast. It excludes initial-reduction and terminal-
broadcast tails and host I/O according to source/PROTOCOL.md. Local clocks
record setup and final H only; no full per-H profile can be inferred.

## Read sources and identity pins

Root: `continuation_research_20260926/resident_integration_v1/`.

| Source | SHA-256 |
| --- | --- |
| portable-v1/contract.py | f5aba2116596a62ee894c361046ca4ecfd91ea0dbac358a503d1d99c85ce38b6 |
| portable-v1/driver.py | a9815d1d09a761d5224d9b60f1e805085d20b55cb757d43cf61f11de9e61c67a |
| raw_audit.py | 254f3eb2bb497b8d3ef2c907241f32e8e7af6471ee575e2f55d2b762d6234e76 |
| endpoint_audit.py | 4c4f9973723de37364b630cfbc4f2277c0ee2ee5d549ecae75bdc93d702c9e13 |
| test_runtime.py | e3e8cb097d5ac081458b221b54163d7b82de7da1e6597ed1055df1feb7874343 |
| candidate-v2/dense/source/kernel.csl | 2122d693e49bcf56cebed6cbc757fe8780bd1b6e56587e6dd861b480bfbbcb4f |

Also read the complete inherited ABI5 numerical auditor, geometric static
contract, local Neumaier oracle source, ABI27 endpoint/runtime tests, actual
`build/bin/out_rpc.json`, static-audit source/result and compile ACK result/
intent/terminal-transport records. These observations establish contract
understanding, not an actual native endpoint or runtime admission.
