# Independent row-offset replay review

Final verdict: no further concrete source/host/orchestration blocker found after
the parent corrected the following-arm failure guard. Eight independent local
tests pass in `independent-tests-v1/result.json`. No SDK, compiler, simulator or
SSH was invoked by this review.

| File | SHA-256 |
|---|---|
| device/pe_replay.csl | 38d7b16e692714ef79f4e1d0f3b7e307db972b8a02828c9533d27084d3e06a3f |
| device/layout_halo.csl | 4251f1c5bc5d0177355c8ddcab2e9a117fcac6841bf715ce0a38aeed18a905c8 |
| simulator_driver.py | 059454dbf675c7b1d9087c9498c435a104f38a77c4de7d7a1d260fcdf70a5377 |
| remote_runner.py | 8163b30378069c20bf80203e76a5cda6783f679edac333ca9bb7287f7186c05f |
| launch_tiny.py | 9870dd0ca18aa044c3b10d3840407349bf49f1071076e98dc6e93f4c0e51ff6b |

Read the complete PE, layout, driver, runner, launcher, plan and the PE/runner
diffs from preserved framing replay. Source and sink roles are x1 and x0.
The four original subranges end at11,15,10 and9, all within24 elements.
Scratch preparation selects the same source subrange in both modes, fills its
tail with65535 and runs before the header transfer. The full scratch history
captures the prepared prefix/tail in both arms. Sink scratch history stays at
0xdeadbeef. No scratch rewrite is reachable until the source's final value
callback calls finish_coach and prepares the next buffer.

Mode1 selects an offset-zero row scratch descriptor. Both arms retain original
fabric extent1 and receiver memory capacity24. The value source offsets,
receiver, routes, explicit queues/DSRs/tasks/UTs and header containment remain
unchanged. The new code/data allocation can perturb either arm, so mode0 must
reproduce a failure in this binary for a passing mode1 to support the intervention.
There is no demonstrated odd-offset prohibition or guaranteed scratch alignment.

An independent host oracle, built by slicing complete source arrays, agrees
with every expected source/sink/header/transition/scratch word. It checks728
completed output words plus8 configuration-echo words per arm. Intentional
scratch prefix, scratch tail, sink scratch and unused source-tail corruptions
are rejected. Transition offsets retain their original semantic subrange meaning,
including when the physical row operand is an offset-zero scratch prefix.

### Following-arm guard correction

The inherited runner would have continued to mode1 after an unclassified
non-timeout constructor/load/H2D/D2H failure when monitor and SDK stop errors
were absent. That contradicted the plan's infrastructure-failure stop rule.
The parent corrected only this new runner. It now permits the next arm after
a fully captured eight-record PASS, a fully captured content failure with rc2,
or an explicitly allowed cleanly reaped timeout. All other driver outcomes stop.

The independent tests compile only the actual guard AST, replacing its trace
file read with a supplied trace-state argument. They verify normal content-fail
continuation, constructor/load/I/O exception and partial/short capture stops,
unexpected return-code stops, timeout disposition and the precedence of SDK
stop, monitor, termination, trace and deadline guards. No runner or subprocess
is executed. The previous frozen framing runner remains unchanged; its observed
two fully captured content failures are not invalidated by this prospective gap.

One compile120s and two distinct runtime arms90s each remain the bounded plan;
the outer runner420s and SSH570s limits contain them. The launcher retains one
SSH process, no retry, fresh paths and bounded regular-file retrieval. Actual
source identities, raw data, logs and static/initialization ELF records still
need an independent post-capture audit. Completion status alone is not correctness.
