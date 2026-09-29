# Independent release review: sole ABI27 full-3000 run

29 September 2026. **No blocker found for the scoped claim of one complete cold
3,000-row QEq solve in the SDK simulator with an independently accepted endpoint.**
The actual receipt ACK has now completed. This review does not establish a
comparative speedup, physical-hardware result, whole-trajectory replay or
publication-ready contribution.

## Evidence checked

The reviewer read the fixed audit wrapper, saved audit result, numerical output,
local custody-join source/output, actual retrieval/process records and final ACK.
No SDK, solver, numerical auditor, reference calculation or remote action was
rerun. Local checks only parsed existing records, compared source text and hashed
preserved files.

- `audit_once.py` is exactly SHA
  `28527ba639c2063428911e07cfd243e3f93d8041a0ba20df6b622fe5888f9afc`.
  It pins the unchanged ABI27 raw/endpoint auditors, fixes the sole returned
  capture and original fixture, and accepts no alternative inputs or gates.
- `capture-v1/result.json` records one bounded process, return 0, known
  termination, empty stderr and 1.1827838 seconds. Saved audit output is SHA
  `7c8f96ac5f3dc6f770373039332067c2e0ef2f4bcccd374234e0ff741393dbeb`.
- All **2,108 receipt-listed files** were independently rehashed; every size
  and hash matches. The retrieved tree has those files plus the receipt itself.
  Receipt SHA is
  `43116ec3763dd873d7936612f9e26c0985befdfe1136a49c79d1121c2ae12459`.
- All **2,056 original package entries** join the returned receipt and local
  preparation identities. The original source manifest, compiled admission,
  portable driver and method input remain fixed. Audit session-result and
  session-metadata hashes join the receipt-listed returned files.
- Runtime status records return 0, no timeout/fatal/monitor/spawn/termination
  error, no surviving descendants, and all resource-limit flags false. The
  orchestration duration is 54,461.874154 seconds; it is not device performance.
- Actual ACK source was independently reconstructed from the pinned reviewed
  ACK producer and exact manifest/receipt. It matches byte-for-byte at SHA
  `00ba91807218588ab27c403881fb54b5d1b1a894669e54ef7c2e8e8672f05605`.
  Its intent binds those bytes; stdout and saved result agree; transport records
  one SSH process, return 0 and known termination. ACK result SHA is
  `5310bd2e15c74f81407d06a3ae73052a9d630d45e7ce453aad4f656c6aa0969d`.
  It acknowledges the exact receipt, reports all jobs received and shutdown
  unarmed. This is completed evidence, not the earlier pending-ACK state.
- `join_once.py` was read in full. Its saved one-process result passed in
  0.2358234 seconds. The join intentionally leaves the frozen raw-auditor flags
  unchanged and adds the separate custody conclusion. It relies on the retained
  collect/ACK byte checks rather than being a standalone replay of every source
  and remote proof. The additional local checks above corroborate those joins.

## Numerical result

The frozen audit reports clean reason 1, 52 updates, 5 explicit checkpoints,
57 H products, 4 restarts and 622 solver SUMs. Online and independent endpoint
gates pass without changing the requirements:

| Independent metric | Observed | Limit |
| --- | ---: | ---: |
| Original-order projected relative residual | 3.675046815132618e-7 | 1e-6 |
| Maximum absolute charge error | 3.9601988532922405e-7 | 1e-6 |
| Scaled neutrality | 5.884727708241788e-10 | 2^-24 |

The native online criterion remains 5e-7. The first Hp replays exactly from the
actual captured first p, and the final Hq exactly from actual terminal q.
The original-order reference is fixed and local; it was not a supplied starting
state. The single host entry uploaded only method chi/B and started cold.

The endpoint and total counts agree with the earlier host screen, but agreement
does not prove equality of every intermediate iterate or arithmetic operation.
Final gradient replay is conditioned on captured division words; division/sqrt
accuracy and the entire trajectory are not independently certified. Full
compiled initializer proof remains distinct from prefix-only loaded CSR
readback. These limitations do not contradict the stated endpoint result.

## Exact timing boundary

The reported **26,029,679 cycles** are the frozen *common-root bracket*, with
start 3,783 and end 26,033,462. Source placement is unambiguous:

- Start is `before_root_broadcast()` during BOOT: **after the initial BOOT
  reduction, immediately before its broadcast**.
- The interval includes that BOOT broadcast, cold matrix/transport setup and
  setup agreement, pilot initialization, all solver updates/checks and terminal
  state capture, and the final reason-consensus MAX reduction.
- End is the same hook with `pilot_phase == 101`: **before the final terminal
  broadcast**. That broadcast, its completion bookkeeping, QFP9 and command
  unblock are outside this bracket. Host transfers, launch overhead, SDK stop,
  compilation, retrieval and independent auditing are also outside it.

The post-setup pilot bracket runs from 95,339 to 26,033,778, giving 25,938,439
cycles. Its end is recorded after the final broadcast and consensus/status
checks, 316 cycles later than the common-root end, but still before QFP9 and
unblock. Therefore the difference between bracket lengths (91,240 cycles)
must **not** be called pure setup cost: their start gap is 91,556 cycles and
their end gap is 316 cycles. No timestamp was replaced with a QFP printed tick.

Safe wording is: **"The accepted run used 26,029,679 simulated cycles in the
instrumented common-root bracket, including cold setup and solver work and
excluding the initial BOOT reduction and final broadcast tail."** Avoid an
unqualified host-to-completion or all-PE-completion latency claim. Preserve the
raw recorded boundaries for future matched comparisons rather than silently
adjusting this result.

## Release scope

The missing actual ACK has been closed; no remaining acceptance blocker was
identified in the inspected evidence. Report one accepted cold solve for this
represented frame and mapping. There is one native run, no matched full-size
speedup comparison, no multi-frame or size-scaling result and no physical WSE
execution. The source's broad `full_solver_qualified=false` and replay caveats
should remain preserved rather than overwritten to make the claim stronger.
