# Checkpoint/restart experiment, 22 September 2026

## Current state

### Latest: full static gate passed; runtime pipeline launched

Full-compile-v2 completed successfully: compiler wall time 1381.097 seconds,
all 1500 real images, maximum static endpoint 47760 bytes, minimum headroom
1392 bytes. This is static slack, not a measured dynamic stack bound.
The 1525 compile receipt-listed files were retrieved and acknowledged.
Receipt SHA256: e6377bbd452bb27d8d9f61554bc6816e77443b3315c4d9e6d70c448e48f4ce41.
Full static audit SHA256: b7c76704c263a4a8d768afd425f4263934994575273eec19d2d345197c522add.

Runtime preparation and local package review passed, including exact compiled
bytes, all-owner audit, source/input identities, and absence of stubs. Five
additional offline tests pass for raw SDK-wire/capture binding and pipeline scope.
Runtime package: 1528 files, 222291482 unpacked bytes; no compiler or CPU oracle
is sent for execution. The original sources and previous outputs are unchanged.

The single bounded runtime pipeline is now launched as exec session **8859**:
`python -B continuation_research_20260922/checkpoint_probe_v1/runtime_pipeline.py`.
Do not launch it again. Remote namespace:
`/home/ubuntu/qeq-checkpoint-probe-20260922-runtime-v1`.
Job: `qeq-checkpoint-probe-runtime-v1-20260922`.
Local progress: `runtime_control_v1/runtime-v1/stdout.txt` (read only progress
lines; its eventual EVIDENCE line contains a large base64 archive).
Final pipeline record: `runtime_control_v1/pipeline-result.json`.

This pipeline requests one runtime of at most 7200 seconds, retains and verifies
results, acknowledges delivered custody regardless of scientific success, cancels
the shutdown countdown, and runs a bounded local numerical audit only after
complete successful readback. It performs no retry, cleanup, full solve, or VM
shutdown. If transport or termination is uncertain, it does not acknowledge the
guard job. At the time of this record the runtime result is pending: no new
solver speedup, convergence, or checkpoint correctness is claimed.

### Continuation update: corrected full compile in progress

The earlier full-compile-v1 attempt below is historical, not live. It stopped
after 718.884 seconds because the host monitor misclassified our own root-owned
VM guard during its systemd pre-exec phase. Read-only journal evidence tied the
observed PID to the exact guard service on the same boot. That failed attempt's
eight returned files were preserved and acknowledged; no simulator ran.

The narrow guard-recognition correction passed 15 offline tests, and six
transport-lineage tests passed. A fresh full-compile-v2 operation is running in
exec session **48987**. Its remote namespace is
`/home/ubuntu/qeq-checkpoint-probe-full-20260922-attempt2-compile-v1`.
Check `full-compile-v2/pipeline-result.json` and, while running, the tail of
`full-compile-v2/compile-v1/ssh.stdout.txt`. Do not duplicate it or open another
remote Python session during the monitored compile.

The five-full-array runtime driver passed eight fake-SDK tests. The derived
runtime controls passed 13 offline tests (`runtime-control-tests-v2`); a
mistyped driver fingerprint found by the first local test run was corrected
before any runtime package was prepared or sent. Earlier failed local test
captures remain preserved. No simulator has been launched yet in this update.

`prepare_runtime.py` requires completed full static/custody evidence before
generating the fresh `runtime_control_v1` controls. Their runtime ceiling is
7200 seconds, with one SDK session/start, three H operations and five full-array
terminal reads. They do not execute a complete QEq solve, retry, or shut down
the VM. Runtime outputs must still pass independent custody and numeric checks.

### Earlier start record (superseded by the update above)

The existing EC2 instance i-05427334d0e0bf830 was started at the user's request.
AWS confirmed `running`, public IPv4 **13.60.34.91**. SSH host identity uses the
previously verified alias 13.48.56.68 and the existing crbrs.pem key.

The selected eight-owner diagnostic compile and static audit passed. A single
all-real 1500-owner compile is now running through `full_compile.py run`, local
exec session **33279**. Do not launch it again. Compiler time is capped at 2400
seconds; the surrounding transport is separately bounded. Its pipeline retrieves
and verifies the result archive, audits the all-real build, then acknowledges
received outputs and leaves shutdown disarmed. It never starts a simulator.

Check `full-compile-v1/pipeline-result.json` for completion. Until that file and the
retained evidence exist, full-grid fit remains unverified. Current local progress
is in `full-compile-v1/compile-v1/ssh.stdout.txt`. Read that file rather than opening
a second remote Python session during the monitored compile; a competing process
is intentionally grounds to stop this compiler. No automatic retry is authorized
by this pipeline. On transport uncertainty, inspect state before any further action.

## Completed today

- VM start and read-only identity/guard/resource checks. All earlier guard jobs
  were received; no earlier compiler/simulator remained active.
- A separate ABI-v2, three-H probe derived from immutable full solver V3. Parent
  manifest SHA256: 2046e76b1c0b7fdce30f572685f7a5382641d76a11fff00311b24feea5742736.
- All 1500 native matrix modules, inputs, native H0/H1 implementation, routing and
  reductions remain byte-identical. Production and earlier evidence were not edited.
- Fourteen positive/adversarial local tests pass (`tests-v3`). The first two test
  attempts are retained: a CRLF anchor issue and an incorrect test edit-count
  expectation were corrected locally before any remote compiler launch.
- One host-only feasibility check on the preserved CPU first iterate gives modeled
  checkpoint eta 0.4567424655, far above 5e-7. This supports testing the rejected
  checkpoint path; it is not a prediction of exact native arithmetic or timing.
- One selected compile completed in 119.448 compiler host seconds. All 1523
  receipt-listed outputs were retrieved, hashed, and acknowledged. It was never run.
- Eight real images passed static checks: maximum endpoint 47760 bytes, minimum
  headroom 1392 bytes, required reserve 1024 bytes. The remaining 1492 images are
  stubs and must never be simulated as a scientific grid.
- Eight additional local full-build transport/admission tests pass. Reboot changed
  idle service process identities; the copied monitor now permits only three exact
  observed PID/start-tick identities on boot 41b13af5-1e8d-451a-95b9-897015cb561b.
  New worker children and other compiler/simulator processes remain conflicts.

## Evidence identities

- Selected candidate: 42965d0d323569af32da109017bf329764e2ca299cf26b0c976cef11f3e69db1.
- Full probe candidate: 48d76d0771a58313a29192b62d8b13ae968600f0a253eca4a8062e5d1936786e.
- Selected compile receipt: 55a6cd0ab7fa66d44a20dbfa5045f0cf2713de449705c2e466da64865d937ff6.
- Selected archive: f0c76230e21daee2f2e3b75b03f1d88966d6a8feb6ff9668b4c7f2baf3d1c241.
- Numeric trace checker: 79c8605663f85d1de16ddd2c07dc57d3f8413010394c600bee4f8810fbfb33da.

The checker replays actual native quotient values, reports quotient equation
errors, and separately checks the next Hp against the existing exact gamma112
bound. It does not certify native division/sqrt accuracy or independently replay
the initial charge update. Source/compile/runtime custody must be bound separately.
Synthetic fixtures must never be reported as native results.

## Next scientific decision

After the all-real static gate and result custody pass, prepare one bounded
mode0 -> mode1 -> mode0 runtime. It must verify the true residual replacement,
constrained-Jacobi restart, and next Hp. An accepted first checkpoint means the
restart was not exercised. A successful probe still does not establish convergence.

Then obtain a converged native solve with independent residual, charge and
neutrality checks before any matched-workload comparison. No new solver speedup
has been demonstrated today. The earlier 35% improvement was simulator experiment
turnaround, with unchanged instrumented pilot compute cycles.

No physical hardware, new instance, resize, cleanup, or prior one-shot retry was
performed. The VM remains on for this bounded full compile. Old automations remain
paused; none was reactivated or created here.

## Later checkpoint diagnostic update

The two-hour runtime recorded above timed out without terminal arrays; all
retained outputs were retrieved and acknowledged. This is not a deadlock or
input-transfer bottleneck proof. See ../checkpoint_trace_v2/SESSION.md for the
separate progress-instrumented diagnostic, preserved intermediate failures,
successful all-real build, and current bounded runtime. The original probe
source and evidence remain unchanged. No new solver speedup has been verified.
