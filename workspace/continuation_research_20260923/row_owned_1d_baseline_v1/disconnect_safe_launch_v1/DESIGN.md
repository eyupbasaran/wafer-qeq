# Disconnect-safe launch source alternative

Source-only review preview. No operational controls, package, SSH call, compiler or simulator is created or executed by these files. The original launchers and failed run remain unchanged.

## Why the original operation stopped

The authoritative saved observation is `../selective_exact_full_live_observation_v2/capture-v1/stdout.txt`. It records runtime `monitor_error=BrokenPipeError`, process return -9, a known-terminated group, and an absent retrieval manifest. The guard had reached `awaiting_results` with exit120 and no receipt. This is an orchestration failure; it does not diagnose numerical failure or a solver deadlock.

The exact source path is:

1. `../selective_exact_full_runtime_control_v1/process_support.py:137` prints progress to inherited SSH stdout with `flush=True`.
2. The broad catch at160 records the print exception as `monitor_error`. The finally path at168-169 then terminates the owned science process group. The driver had still been waiting for its first terminal readback.
3. `remote_once.py` writes its operation record in `finally`.
4. The inherited `runtime_once.py` bootstrap waits for that supervisor, verifies custody, then calls `guard finish` with its output directed to SSH stderr. Receipt construction occurs only afterward.

The second output failure is a source-order explanation consistent with the observed guard transition and missing receipt, not a captured second exception. Exit120 is retained as observed, without inventing a complete guard response.

## Minimal new transport shape

The existing admission checks, exact package extraction and `guard begin` run once. Immediately afterward the bootstrap forks once, ignores session HUP and creates a new session. The detached child redirects stdin to `/dev/null` and stdout/stderr to exclusive regular files inside the same namespace. It then performs the unchanged supervisor spawn, bounded wait, custody checks and guard finish. Its monitor and guard therefore no longer write to an SSH pipe.

The SSH parent returns **process created only**. If that response is lost, state is unknown and the only next action is read-only observation. Neither an absent response nor a disconnect permits another science invocation.

The detached bootstrap flushes and closes its namespace log descriptors before hashing receipt inventory. It publishes the existing-format receipt independently of any network collector. It does not print an evidence archive. A later separately reviewed read-only collector waits for stable parseable receipt bytes, verifies pre/post file identities, retrieves into a fresh local capture and invokes the existing evidence verifier. ACK and numerical finalization remain separate. A created PID or existing guard entry is never a scientific success or a complete receipt.

## Exact additional initial inventory

`derive_remote` changes only the closed initial-inventory gate, admitting four explicitly validated files:

- `.transport/launch-intent.json`
- `.transport/bootstrap-owner.json`
- `.transport/bootstrap.stdout`
- `.transport/bootstrap.stderr`

The private directory, owners, file types, bounded sizes, fixed transport contract and package-manifest identity are checked. No arbitrary `.transport` contents are exempted. All existing package hashes, provenance checks, operation limits, child watchdogs and post-operation source preservation remain unchanged. The new files and sealed logs enter the final receipt.

After successful custody and guard finish, a publication marker says only `OPERATION_TERMINATED_RECEIPT_PENDING`. If publication fails, an exclusive bootstrap-failure record preserves that fact; it never fabricates a receipt or changes the guard. The same handler covers post-fork session, descriptor and owner-record setup failures before the operation starts. A partial receipt must still fail complete-evidence admission.

## Deadline and VM policy

The only allowed absolute deadline is **2026-09-23 10:00:00 Europe/Istanbul, 07:00:00 UTC, epoch1790146800**. Admission requires the original outer-operation bound plus180seconds publication margin to fit before that time. The caller must place this exact deadline and returned transport contract into the new package manifest. It must not roll the date forward or extend an existing operation. If preparation finishes too late, the new operation stays unlaunched.

Existing runtime/compiler per-process wall bounds are not extended. After the child is known terminated and guard finish completes, an absolute-deadline SIGALRM covers log sealing, hashing and receipt publication. It raises into the preserved-failure handler at07:00UTC; the existing inventory/byte caps remain. The180-second admission margin alone is not treated as enforcement or as a new science allowance. No shutdown request, shutdown timer arm, cleanup or automatic ACK is added. The VM remains on.

## Integration still required before use

This is a small source transformation, not an executable replacement launcher. Root must first resolve and preserve the failed predecessor under a separately reviewed custody operation. The absent original receipt cannot satisfy the old receipt-based gate. Then a fresh operation controller must bind the reviewed new source, exact predecessor evidence, complete package, fixed deadline and exclusive launch intent; execute at most one SSH intake; record ambiguous dispatch honestly; and use a separate read-only collector. Do not reuse an old controller's synchronous `EVIDENCE` parser for the detached acknowledgement.

Synthetic tests exercise source preservation, strict four-file inventory admission, deadline predicates and alarm placement, descriptor ordering and no-retry semantics. They do not exercise Linux `fork`, SDK/compiler execution or real disconnect behavior. Source readiness is not operational qualification. A separately approved, bounded Linux toy with no SDK/science should verify detachment, deliberate SSH disconnect, stable receipt retrieval and the fixed deadline before this transport launches a scientific operation.
