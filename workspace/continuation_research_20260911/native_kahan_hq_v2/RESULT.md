# Native canonical Kahan Hq: six-call qualification passed

11 September 2026. **The complete bounded operator test passed.** All six
s/t/q/s/t/q calls, repeated-input checks, final matrix echo, SDK shutdown and
independent numerical/infrastructure audits completed. The earlier v1 timeout
record remains unchanged and failed.

## What is now established

The native 8-by-8 stationary-block implementation reproduced the specified
complete-row FP32 Kahan recurrence for three fixed vectors, each tested twice
in one simulator session. The unchanged independent saved auditor matched all
18,432 intermediate sum/correction words, 1,152 output words and 24,192 packet
payload words. Input ownership, poison/reset state, tags, completion counters,
14 raw records, all 267 SDK operations and initial/final matrix identity passed.
The two observations for each input are reset/repeat checks, not independent
statistical trials.

This closes the bounded Hq port qualification. It does not qualify a complete
checkpoint, native iterative solver, accepted QEq solution or physical device.
The 192-row fixture is a principal arithmetic slice, not a standalone chemical
system. The exact Kahan order is this comparison's arithmetic contract; a
chemistry requirement for this particular accumulation method is not established.

## Measured instrumented intervals

All six calls recorded the same root-clock endpoints and intervals:

| Input | Calls | Total cycles | READY to Q_READY | Q_READY to DONE |
| --- | --- | ---: | ---: | ---: |
| s | 1, 4 | 305,895 | 14,965 | 290,930 |
| t | 2, 5 | 305,895 | 14,965 | 290,930 |
| q | 3, 6 | 305,895 | 14,965 | 290,930 |

The first window includes input conversion/distribution and its protocol. The
second includes Q_READY release, ordered computation/carry/return, observations
and DONE gather. Its 95.11% share identifies a stage window, not pure arithmetic
or communication. PRECHECK, host transfers and the final DONE release are outside
these intervals. No wrapper subtraction or different-arithmetic speedup is used.

The serialized eight-block carry and observable scalar arithmetic make this a
costly implementation candidate, but this measurement is not an intrinsic lower
bound on Kahan or a complete-solver comparison. Prior ordinary/Neumaier timings
are different arithmetic/implementation contracts. Do not multiply this 192-row
cost into the 3,000-row host work ledger to claim end-to-end latency.

## Execution and limits

Only the fresh namespace and transport time budgets changed from v1. All eight
CSL files, driver, ELF parser, input-only fixture and full numerical auditor
remained byte-identical. One SSH, one compile and one simulator session were used;
no retries, cleanup, old-file overwrites or physical execution occurred.

Compilation took 32.628 wall seconds; runtime completed in 397.426 seconds under
the 480-second bound. Total launch/return took 435.313 seconds. These wall times
include orchestration and observation transfers; they are not device performance
results. Compile, runtime, bootstrap and SSH all exited zero with known recorded
termination, without timeout, forced termination or live descendants. A recorded
successful SDK stop is present. No global VM process census is claimed.

Independent infrastructure review authenticated all 144 returned files and 143
indexed hashes, with zero exclusions and zero simfab trace files. All 78 original
ELFs (64 compute) remained unchanged after execution; three generated auxiliaries
were separately inventoried. Maximum static low-memory endpoint is 35,952 bytes.
Dynamic stack/spills and generated-auxiliary loader/SRAM semantics remain outside
that static-fit claim. This does not establish full-water or full-solver fit.

The unchanged-source success supports the previous diagnosis of an undersized
session budget. It does not retrospectively turn v1's partial evidence into a
completed run. Both versions and their distinct outcomes are preserved.

## Research decision

This is concrete implementation progress, not a new QEq speedup or a publishable
performance result. Stop repeating this microkernel qualification unless source
changes require it. The next scientific discriminator is a reliable pure-auxiliary
baseline that reaches the same final-charge gate as hybrid and linear-q, paying
all residual recomputations, refinement, checks and history costs. A weak or
rejected baseline cannot establish our advantage.

The separate engineering milestone is the full checkpoint's native arithmetic
association and endpoint requalification, followed by matched accepted-solve
timing. The legal packed-phase ledger is already complete. See
[next research question](review/NEXT_QUESTION.md); no new baseline or full solver
experiment was executed in this unit.

## Evidence

- [Independent numerical result](review/evidence-v1/result.json):
  SHA-256 73ce6d4c940907c5d9356fe52a527ee240376907d9116511815f255df42a38f9.
- [Bounded local numerical-audit receipt](review/launch-v1/result.json):
  one terminated child, 0.2590330 wall / 0.25 CPU seconds; zero new H products.
- [Independent infrastructure result](review/infrastructure-v1/result.json):
  SHA-256 73f0335da4172b4fb5e1fb7916d019328624551d47cf3ad595b66b0744785484.
- [Launch disposition](launch-v1/status.json) and [prospective review](ROOT_REVIEW.md).
- Frozen package SHA-256:
  780e0815a01ae884e193801a1f8c869b36f9d4642125f205ae3ad894e5e9d8e7.

Root reviewed the unchanged full auditor and all returned results, the new
infrastructure-auditor diff, process receipts, and post-run identities. All 12
unchanged deployed-file pins still match the v1 frozen manifest in both versions.
