# Policy 1: actual custody and matched comparison

**PASS for the completed selective-accumulation CHO105 simulator run.** The
frozen numerical acceptance result joins the actual runtime receipt, process
custody and completed ACK. This case gives a modest complete-solve cycle
reduction. It does not meet the predeclared 10% follow-up threshold.

## Exact actual evidence

| Evidence | SHA-256 |
| --- | --- |
| Runtime receipt, 191 listed files | `1b32c46c6752f591f1592bc711703a6e7ea70e15ecb5c50c56008f51904acf80` |
| Frozen numerical output, `actual-selective-v1.json` | `9b43c840011b8697b62e1005209f1774faa6f6fd49822d135992dac5b211df0c` |
| Actual runtime ACK | `20cc084e83f5f625bd47196a35ca8adc12d3f02a5708b9adedd68601b1d89591` |
| Runtime process-status record | `d4464b1da26d5f21a85bac1381e8d227206ea56fb00858599091605f2b820cec` |
| Terminal simulator log, 10,219 bytes | `225f91c32797f42aca6777fe0eb35e94e4f7d108c54a7bdfbb570d63068407ed` |

The returned tree equals the closed receipt inventory plus the receipt itself.
Every file hash and every frozen input were checked, with no links. Operation
and retrieval records agree on one policy-1 runtime session, no compilation,
no retry, no cleanup and successful termination. The exact recorded command
uses the admitted driver/build/three-file fixture and explicit policy 1.

The runtime group is known terminated with return code 0, no descendants,
timeout, termination intervention, monitoring/spawn error or output-limit
failure. The pinned fatal-record scanner was independently applied to the
terminal simulator log and found no matching fatal record. Traces are absent.
Bootstrap/supervisor/runtime PIDs 54359/54360/54361 have distinct recorded
identities and ordered start ticks. Detached launch stdout, source, intent and
terminal transport records agree. The exact retrieval and ACK generated
sources, intents, commands and one-process terminal records also agree.
ACK stdout equals its result and acknowledges the exact receipt, with all
jobs received and shutdown unarmed at that ACK.

The read-only ELF recheck matches the recorded post-runtime result: all 49
original images are preserved, with only the three declared SDK-generated
auxiliary ELFs added. The actual local audit command, terminal record and
stdout bind the frozen auditor, admission, prospective binding and retrieved
capture. The audit joins all 85 raw reads, full matrix persistence and all35
arithmetic censuses `[1,55,1,1,51,4,0,0]`.

## Accepted complete cold-solve comparison

| Metric | ABI29 accurate | ABI30 paired accurate | ABI30 selective |
| --- | ---: | ---: | ---: |
| Root cycles | 3,708,288 | 3,714,513 | **3,492,173** |
| Updates | 48 | 48 | 51 |
| H applications | 51 | 51 | 55 |
| Checkpoints | 3 | 3 | 4 |
| Restarts | 2 | 2 | 3 |
| Scalar SUM operations | 560 | 560 | 602 |

Compared with the strongest existing accurate control, selective accumulation
saves **216,115 cycles: 5.8278914691%**, a **1.0618855366×** speedup. Against the
common-scaffold ABI30 accurate control, it saves **222,340 cycles:
5.9857106436%**, a **1.0636680943×** speedup. These are reductions in the same
complete native root-cycle bracket, including cold setup and controller work.

The selective run takes three additional updates and four additional H
applications. Its lower arithmetic cost produces a net benefit on this case
despite that convergence cost. The whole-solve result is smaller than a
standalone operation saving would suggest. Per-operation cost was not isolated
by this comparison and should not be inferred by dividing total cycles by H.

All original numerical gates remain unchanged. Selective endpoint values:

- Online relative residual: `4.2142696088376397e-7` against `5e-7`.
- Independent true projected residual: `3.874332515118132e-7` against `1e-6`.
- Maximum absolute charge error: `3.495209736359417e-7` against `1e-6`.
- Scaled neutrality: `4.240431717726903e-9` against `2^-24`.

First actual Hp and final actual Hq pass the unchanged exact-dot empirical
acceptance rule. The final Hq is bound to post-projection terminal q. This is
not a universal accumulation-error theorem or a full trajectory replay.

## Interpretation and limits

This is a real, accepted small-system engineering gain. Its size is below the
10% prospective prioritization threshold, so the result does not support
extending this particular variant solely to pursue a larger headline number.
The threshold is a research-priority criterion; the numerical result remains
valid. No correctness gate or measurement boundary was changed to obtain it.

There is one frozen 105-row case and one native run per new policy, with no
cross-frame, larger-system or physical-hardware evidence here. Selective
accumulation remains unqualified at 3,000 rows. Publication novelty and broader
robustness are not established by this comparison.

The 460.320-second host duration is simulator/orchestration wall time, not
device performance. This independent review was local/read-only except for
this new note, took 1.373 seconds, and performed no remote action, numerical
audit rerun, reference load/recomputation or native execution.
