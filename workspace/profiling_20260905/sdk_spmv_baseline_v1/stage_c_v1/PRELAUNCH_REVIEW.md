# Stage-C independent prelaunch review

Reviewed locally on 2026-09-08. **Source-review decision: proceed with the bounded correctness operation, subject to its preflight and compilation gates.** This review did not contact the VM, invoke a compiler or SDK, run a simulator, or produce a performance result.

## Scope and source identity

- One fresh WSE-3 simulator-target build on 105 compute PEs, arranged 15 by 7; one runtime session and the frozen eight scalar SpMV calls. No full PCG, new chemistry, timing retrieval, physical endpoint, retry, or cleanup.
- Stage-B preparation remains pinned to `b85c42855ae6aafa0d0de2a58df31dd8e624581f43b7d0d6b6a21a1ee06b2c1c`. Stage-A inputs and its three selected two-RHS fixtures remain unchanged.
- The candidate is explicitly an SDK-derived WSE-3 correctness port with the prior bounds correction. It must not be labelled an unmodified official SDK result.
- `port_wse3.py` makes 16 exact, reversible edits in the wrapper kernel/layout. It removes the unused synchronization module and its reference-clock interface, then moves SpMV input queue 1 to freed queue 5. Input queues are `[4,5,6,7]`, output queues `[2,3]`; the identified memcpy input-queue-1 conflict is removed.
- The full SpMV PE stays byte-identical to Stage B, SHA-256 `906f802694dc6e7000a2d72b83406a964401edc426da59f83a8603ad4ccdbf3a`. Arithmetic, accumulation order, reset/routing code and the bounds correction are preserved. Standalone timing exports retained in the source cannot be accessed through the Stage-C adapter.

## Reviewed launch sequence

1. Create the exclusive local package from authenticated predecessor files, the mechanically derived port, and exact Stage-C source snapshots. Revalidate the frozen numerical policy before publishing the archive. A changed source or failed gate leaves the partial new namespace preserved and does not authorize a replacement run.
2. Enter the exclusive deployment intent, use the fixed authorized host and fresh remote namespace, verify archive length/hash and every tar member before creating that namespace, then start one detached worker. Existing namespaces and duplicate or unsafe archive members are rejected.
3. Verify package files, the pinned SDK image and launcher hashes. Run the single compiler command with a 900-second timeout. The host worker and its ELF parser require only the Python standard library; NumPy is imported only inside numerical/capture functions executed through the SDK Python path.
4. Before runtime, require the exact parameter echo and 105 compute ELFs; check allocated low-address section fit/non-overlap and record the complete build inventory. The reused memory helper path resolves to the existing unroll2 package and matches SHA-256 `32a14d5eee4632114b3a9f9510c92c89b9ddc3f5f2d18044927f52556bec4f35`.
5. Reauthenticate package, inputs, frozen oracles and preload inventory before SDK import. Run one session with a 600-second timeout. Only eleven non-timing arrays and `f_enable_tsc`/`f_spmv` are allowed; transfers are blocking, correctly typed and column-major.
6. Preserve each returned download immediately, then retain the frozen grouped captures and each pair's numerical report before acceptance. Repeat event 001 receives a distinct pair-indexed report. A failed transfer, echo, numerical check or shutdown stops the operation.
7. Preserve post-runtime inventory and allow only the three named SDK-generated support ELFs as additions; all preloaded files must remain exact. Success requires the full frozen protocol to complete. Retrieve into a separate exclusive local evidence namespace with archive/member/package hash checks; preserve unsuccessful retrieval artifacts.

## Failure preservation and remaining limits

- Download buffers are poisoned before transfer; expected inputs are never used to initialize observed values. Raw uint16-transfer upper bits are preserved, while the frozen checker compares only their defined low bits.
- SDK load/run/operation exceptions trigger one shutdown attempt. A simultaneous primary and shutdown failure retains both errors. On command timeout, the controller signals only its newly created process group, checks for remaining members during the grace period, then sends KILL if necessary. Forced process termination cannot guarantee Python `finally` execution; already flushed transfer files and controller logs remain the available evidence.
- Completed downloads survive a later failure in the same group. Words from a download that never returns cannot be claimed as captured. Post-inventory failures produce explicit failure records. Numerical rejection reports are saved before the frozen harness raises.
- Allocated-section fit is not a dynamic stack bound, a complete resource-liveness proof, or hardware qualification. Actual compiler compatibility and empirical output acceptance are pending execution gates.
- An accepted result establishes only native correctness for these eight calls and three fixed fixtures under the prespecified bounds. It establishes neither a universal FP32 lowering proof nor PCG-ready integration, timing performance, or general chemistry behavior. Removing the unused sync interface means future timing work needs a separately reviewed timing design.

## Local review evidence

Read `common.py`, `runtime_cli.py`, `run_campaign.py`, `sdk_adapter.py`, `port_wse3.py`, `build_package.py`, and `remote_ops.py`, together with their available host tests. The independent local command `python -B -m unittest discover -s . -p 'test_*.py' -q` passed **48 tests**. These are temporary-file, source-transformation and injected-backend tests; they are not simulator evidence. Deployment and signal handling were source-reviewed, not exercised against the VM by this reviewer.

No launch blocker remains in the reviewed source. Package/archive identities must be recorded after this review is included, and any subsequent code change requires a focused recheck before launch.
