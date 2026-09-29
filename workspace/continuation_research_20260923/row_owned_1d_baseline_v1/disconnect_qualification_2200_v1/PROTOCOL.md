# Real SSH disconnect qualification, renewed 22:00 window

This Linux transport toy uses no SDK, compiler, matrix or QEq solver. Old namespaces
and evidence remain unchanged. Its `qualification-result.json` is not a canonical
native receipt. The actual completed failure closure is pinned to
`c650be55c6d4d35169b38179c192b1f76b54479cee57f15687c9bac922f14762`.

## Two connections, no retry

1. Freeze a fresh local plan. One SSH process launches into the exclusive
   `/home/ubuntu/qeq-disconnect-qualification-20260923-2200-v1` namespace.
2. The reviewed child fragment ignores HUP, forks, calls setsid, replaces all three
   standard descriptors and creates its owner record. Only the toy parent differs:
   it waits for authenticated child READY, then holds the SSH channel open. The
   controller kills only its own local SSH process and confirms termination.
3. The detached child waits until that original remote parent is absent or zombie,
   checking PID and start ticks. Only then does it start one tiny Python worker.
   Five progress records must follow that observation.
4. After the worker exits, logs are closed and sealed before the toy result is
   published. Read-only guard queries must show unchanged state and no shutdown.
5. The second SSH connection waits for and retrieves the existing eight sealed
   files. It creates no remote file and invokes no worker. Collection verifies the
   bootstrap has exited and the evidence remains stable. Local verification checks
   complete inventory, launch binding, identity, progress ordering and log hashes.

Failure or ambiguity consumes the operation. No automatic retry, cleanup, guard
transition, shutdown or scientific acceptance is permitted.

## Bounds and deadline

The new fixed deadline is **2026-09-23 19:00 UTC / 22:00 Istanbul**, epoch1790190000.
The adapter authenticates the prior reviewed derivation and changes only deadline
literals/descriptions in memory. All original files are preserved.

The complete toy must fit120seconds before this deadline. Launch readiness has a
20second bound, local SSH termination5seconds, collection70seconds. Remote parent
alarm85seconds and child alarm75seconds cover parent exit wait40seconds and worker
wait5seconds. A timeout kills only the owned toy worker. Files are limited to64KiB.
Root should also use an independent120second outer controller bound.

After tests and review, root may run `python -B control.py prepare`, then
`python -B control.py run --plan-sha256 ACTUAL_SHA`. Imports and tests do not launch
operations. Preparation only freezes local input/source identities.

## Native integration remains separate

After a pass, use `adapter.module().derive_bootstrap(...)` and `derive_remote(...)`
with a separately reviewed future operation and bind the exact returned contract
into its package. Native watchdogs, full receipt retrieval, predecessor custody and
separate ACK remain mandatory. The old synchronous EVIDENCE parser is not a
detached-launch acknowledgement parser.

This test qualifies Linux/SSH descriptor isolation on this host. It does not
qualify SDK child lifetimes, native receipt publication, interrupted-collector
recovery or scientific correctness. No compiler or simulator is used.
