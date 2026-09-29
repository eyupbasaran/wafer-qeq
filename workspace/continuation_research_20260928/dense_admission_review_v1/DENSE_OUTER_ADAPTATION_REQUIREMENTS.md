# ABI27 dense outer-adapter requirements

28 September 2026. Independent source-only design review. No future window,
runtime duration or launch is authorized by this note. No code outside this
review folder was changed; no test, SDK, solver, network or VM operation ran.

The inherited selective transport provides useful custody mechanisms, but its
payload layout, ABI checks and short-run constants cannot be reused unchanged.

## 1. Separate the scientific payload and transport envelope

Preserve the validated **2,047-file scientific payload** exactly: 1,004 source
files, 1,018 build files, 17 admission-evidence files, admission JSON, candidate
manifest, three portable files and three fixture files. Retain its paths,
including `portable/driver.py`, `portable/contract.py`,
`admission/admission.json` and `fixture/initialization.npz`.

The selective parent's `prepare()` instead flattens driver/contract/admission
paths, packages CHO matrix arrays, omits the compiled source tree, and duplicates
evidence under aliases. Replace this preparation boundary explicitly. Define a
separate, closed wrapper envelope containing only the reviewed supervisor,
process/ELF helpers, runtime validation wrapper, metadata-only root binding and
manifest. Check union closure without masking duplicate or colliding paths.

The new `verify_package()` requires authenticated **local** producer bytes.
Several are numerical-auditor sources deliberately excluded from the payload.
Do not upload those sources to satisfy remote callbacks, and do not substitute
hash metadata for callback bytes. The remote gate must explicitly distinguish
root-authenticated local producer verification from its own exact package,
binding, admission and source/build/blob checks. Execute the portable driver
from its preserved directory so `import contract` resolves its frozen portable
contract, not the new outer validator.

## 2. Rebind geometry and stored/runtime build inventories

Use the actual dense ABI27 parameters: 40 by 25 compute PEs, three rows per owner,
1,000 stored compute images, 14 stored I/O auxiliary images and 1,018 total build
files. The inherited CHO values (5 by 7, 35 compute, 49 total ELF images,
`fabric_width=12`, SDK hypersparse parameters) are inapplicable. The historical
dense ELF evidence uses the requested 47-wide fabric and offsets 4,1; its
coordinate decoding remains descriptive, not a placement proof.

Recheck every original source/build identity before and after runtime. The
pinned ELF helper expects three generated ELF files after runtime:
`generated/coord.elf`, `generated/default.elf` and
`generated/MEMCPY_XY_ROUTES.elf`. Inventory them separately from the 1,014 stored
images. Their presence does not prove SRAM fit, placement or overwrite safety.
Review any additional runtime-created paths explicitly; preserve them rather
than cleaning up or counting them as original compiled inputs.

The full solver remains one cold start, one chi/B upload, at most 200 updates
and 400 H applications. Its 28-read ABI and prefix-only CSR scope are already
covered by the reviewed local validator; do not transplant ABI30 full-static
persistence claims or require ABI30-only success fields.

## 3. Derive an honest prospective bound

The chain contains independent constants: initial `signal.alarm(3780)`, fixed
3,600-second runtime, runner `R+180`, outer `R+240`, launch transport 180,
publication 180, retrieval 240, ACK 120 and whole-operation 4,800 seconds.
Changing only `runtime_seconds` leaves contradictory limits. Derive every layer
from one externally reviewed prospective operation record, with a bounded
preflight and an absolute deadline checked both locally and remotely.

The process helper permits TERM 10 seconds, KILL 10 seconds and an optional
one-second reap per owned group. The bootstrap timeout path may terminate the
supervisor and then the separately owned runtime group, up to 42 seconds plus
census overhead. Guard finish has a separate 30-second limit. A conservative
budget must account for launch/upload, remote validation, the command budget,
termination, guard transition, publication, retrieval, ACK and explicit slack.
With the *old* component values, a simple conservative sum is
`180 + (R+240) + 42 + 30 + 180 + 240 + 120 = R+1032`, before extra safety slack.
This is a budgeting illustration, not a proposed new duration or a proof that
large-tree validation/retrieval fits those allowances.

The bootstrap timeout path preserves failure and leaves the guard active; it
does not guarantee a normal terminal receipt. Distinguish bounded operation
failure from successful completion of publication/retrieval/ACK. Do not promise
the latter for every failure path. In particular, neither prior two-H elapsed
time nor a nominal 24-hour window guarantees full-solve completion.

Retain explicit resource/log bounds. Current limits include 192 MiB compressed
packages/returns, 256 MiB unpacked input, 512 MiB receipt evidence, 4,096 files,
4 MiB receipt JSON, 16 MiB host/trace limits and a 1 MiB simulator log. The
simulator-log cap is a literal in the helper, not controlled merely by changing
the manifest field. Calculate actual payload and expected output sizes before
admission. Long duration alone does not justify removing safeguards. Repeated
whole-tree trace scans can add host overhead and should be acknowledged when
planning wall-time; device cycle measurements retain their frozen boundaries.

## 4. Preserve one launch and recover uncertainty by observation

Use fresh versioned local/remote namespaces and exclusive launch intents. A
failed SSH return or missing `DETACHED` line does not prove that the detached
operation failed to start. Never repeat the scientific launch in a new namespace
to resolve uncertainty. Observe the exact job, namespace, package and owner
records, joining boot ID, PID, PGID/SID and start ticks to avoid PID reuse.

The inherited collector uses a zero-wait receipt query: even a present receipt
is not collectible until the bootstrap owner is terminal. Check progress first
and preserve failed captures. Further bounded observation/retrieval must be an
explicit recovery action within the applicable authority, not a hidden retry
of computation or an overwrite of the first capture.

## 5. Use current guard/identity and complete terminal joins

Historical compile identity is evidence, not the current runtime boot or
deadline. Supply and verify the actual current pinned instance/boot, SSH host
identity, reviewed guard hash and authorized calendar bound. Require shutdown
unarmed and all existing jobs received before a new job begins. Join the exact
historical compile receipt/ACK while keeping unrelated jobs unchanged. Expired
26/28 September constants cannot create a new window.

Keep the pinned process helper's full success predicate: return zero, known
group termination, no remaining descendants, no timeout, monitor/spawn errors,
termination intervention, explicit simulator fatal or size-limit breach. Keep
the final fatal scan after termination, initial/final input hashes, trace
inventory and pre/post ELF checks. `known_terminated` alone is insufficient.

Collect an exact closed receipt and raw session tree before ACK. Verify actual
ACK source/intent/stdout/result and terminal transport, the exact received
receipt and final unarmed guard state; a copied ACK flag is insufficient.
Transport success, readback success, numerical acceptance and publication merit
remain separate conclusions. A numerical reason-1 pass still requires the
authenticated raw-auditor execution and all outer custody joins. Preserve cap,
source error, timeout and failed numerical outcomes without promotion.

## Reviewed inheritance

Read in full: `selective_runtime_tools_v1/{adapter,remote_runtime,provenance}.py`,
`cho105_runtime_tools_v1/{adapter,remote_runtime}.py`,
`runtime_control_tools_v2/adapter.py`,
`sdk_bridge_runtime_tools_v1/remote_runtime.py`,
`experiment_control_v1/bootstrap.py`, the pinned process-support helper,
collector and ELF gate. The existing ACK source and ABI27 scientific contracts
were reviewed previously. This note identifies adaptation requirements; it does
not requalify unchanged validators or execute their tests.

## Subsequent design coordination

The SDK author reports that root selected the shorter dense-capable base-v2
derivation, bypassing the CHO/ABI30 layers. This removes avoidable adaptation
anchors while leaving the requirements above intact.

The author's proposed structural reserves sum correctly to `R+1635` seconds:
launch 180, bootstrap preflight 180, runner `R+300`, bootstrap wait margin 60,
fallback termination 45, guard finish 30, publication 180, retrieval 240, ACK
120 and safety 300. No value of R, future calendar window or operation is
authorized here. The 45-second fallback allowance must be enforced as a phase
bound or described as a reserve; elapsed time is not proof of termination.
All timers and absolute-deadline checks still require final source review.
