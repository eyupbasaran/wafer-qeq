# V2 transport-only derivative

Status: PASS_OFFLINE_TRANSPORT_REVIEW_AND_27_TESTS. This unit did not freeze a
package or run network, compiler, simulator, solver, or scientific arithmetic.
The parent selects the current package deadline and controls the actual
operation. A local test pass is not a native-operation pass.

## Exact production diff from preserved v1

Six source lines are replaced; no other production transport edits were made.

| File / value | v1 | v2 |
| --- | --- | --- |
| remote_runner.py: REMOTE | /home/ubuntu/qeq-kahan-hq-20260911-v1 | /home/ubuntu/qeq-kahan-hq-20260911-v2 |
| remote_runner.py: runtime_seconds | 240 | 480 |
| remote_runner.py: runner_seconds | 540 | 780 |
| remote_runner.py: transport_seconds | 720 | 1020 |
| launch_tiny.py: bootstrap initial deadline margin | 660 | 1015 |
| launch_tiny.py: bootstrap runner wait | 540 | 780 |
| launch_tiny.py: GNU timeout | 710 | 1010 |

The three bounds occupy two source lines. Compile 180 s, evidence 90 s, TERM
10 s, KILL 10 s, local reap 5 s, command deadline margin 45 s, trace cutoff
16 MiB, simlog cutoff 1 MiB, fresh RAM/disk floors, SDK hashes, fixed fixture
hashes, package allowlist, six-call protocol result, and failure preservation are
unchanged. One SSH / compile / conditional runtime request, no in-operation
retry, no namespace reuse or cleanup, and exact operation-status qualification
are retained. The package/launch evidence leaves remain named `*-v1` within
this fresh v2 root: they describe the first attempt in this namespace.

## Nested watchdog accounting

Compile plus runtime caps total 660 s. One TERM/KILL group cleanup with its
fallback one-second reap is at most 21 s of explicit waiting, below the 755 s
internal runner alarm; the alarm is 780 - 25. The bootstrap's runner wait is
780 s. If needed, bootstrap can spend up to 21 s cleaning its runner group and
20 s on each of two separately owned command groups, then 90 s retrieving:
780 + 21 + 20 + 20 + 90 = 931 s of explicit waits. This leaves 79 s before the
1010 s GNU watchdog for setup/accounting overhead. Its five-second kill grace
ends by 1015 s, before the local 1020 s SSH wait. Local forced reap remains
separately bounded at five seconds.

The stricter initial bootstrap deadline margin is 1015 s, covering that hard
remote timeout and grace, not merely the 931 s planned wait budget. Existing
parameterized local checks now require 1050 s remaining to prepare and 1035 s
to launch; bootstrap and runner recheck their own margins. These are prospective
budgets, not guarantees that arbitrary filesystem/process-census work finishes
on schedule: the nested outer watchdogs remain the backstop for partial failure
or stalled bookkeeping. No shorter deadline or successful runtime is inferred.

## Tests and byte pins

The four owned files were copied from v1; `run_transport_tests.py` is byte
identical. Tests update the namespace and mocked SSH timeout to v2 and add two
source-only cases for exact bounds, generated bootstrap literals, stale-value
rejection, deadline checks, and cleanup nesting. All prior failure, archive,
fixture, process, and ELF tests remain.

`transport-tests-v1/result.json`: 27 tests, zero failures/errors, 0.125 s test
wall. Executed once through the preserved `local_once.py` with a 60 s limit:
one child, exit 0, known terminated, 0.24273510000784881 s whole wall and
0.234375 s CPU. Only synthetic data and existing fixture bytes were inspected;
there were no numerical array operations.

| Artifact | SHA-256 |
| --- | --- |
| launch_tiny.py | 0a88b6fe23002207bd3f25c274638630d6daaa11b017f73d91385c6b7cd27607 |
| remote_runner.py | deaa7d5b189465078080db4ed2a4652052899cf013b24062665b4ba4c901f0ef |
| test_transport.py | 5f7401579acb974e7dc8ed5c2656da01f00d7a820e6030f674c001beac4b5e6d |
| run_transport_tests.py (unchanged) | 491841e31c08a251a82bd239b75b78e2bbacd6f306ed71e20a79cb5987988f6d |
| elf_gate.py (parent's unchanged copy, inspected by tests) | 49df3b3eaf1e47b7933bd6ad32165ce3614421e932f6b7c0f27b308e6accfa21 |
| transport-tests-v1/result.json | 6d7bb49e3181b0b413ccdbf15763f1881c34d5a1bf2b204a723feb6b0bc90c4c |
| transport-tests-launch-v1/result.json | fd779b209d5b84d447dd6d6afef919e50a5074616891b32eabbd1eeae5d00337 |

V1 launcher, runner, tests, and test-runner hashes were rechecked after copying
and remain respectively `0b8d0e9fbab66265ba5a9cb072cf324334c0624212163d0816960982ce453885`,
`8a7147ccff03f66c9ca5a60e5db5130cd3db808309c19feac5d189daae391b32`,
`978c7ed4ac562b40d4acdd9dbf9dc382db394f800a8518ebf21976097adcb7b1`, and
`491841e31c08a251a82bd239b75b78e2bbacd6f306ed71e20a79cb5987988f6d`.
No v1 file or evidence was changed. Source, driver, fixture, ELF, and independent
numerical-audit copies were supplied unchanged by the parent, not edited here.
