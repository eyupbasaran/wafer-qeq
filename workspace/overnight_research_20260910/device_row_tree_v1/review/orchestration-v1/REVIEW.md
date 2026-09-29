# Independent bounded orchestration review

Verdict: **no remaining concrete prelaunch blocker found** in the reviewed derivative, conditional on the separate fixture/driver gate and parent package freeze. Every process in this review was mocked. No SSH, compiler, SDK, simulator or scientific source operation was invoked.

Reviewed source hashes:

- `remote_runner.py`: `27558530de6a1837f0bd0ae37e8ac8068926c576024f88dbd24e86a434dc21a1`.
- `launch_tiny.py`: `ee1841febe4f859662e00fe71fc518d7d3cc10e2f3799a971b9649abc789f990`.
- `elf_gate.py`: `6c08f2b70c662eba4310a34a1d77e2a32b24e641b3c94105ed8199c664942833`, byte-identical to the qualified native row-owned timing helper.

The initial review found that a deadline-minus500seconds check alone admitted new starts after the plan's04:30UTC cutoff. The parent added explicit04:30 checks to the local launcher, remote bootstrap and runner preflight. The final local test verifies refusal before any transport.

## Gates checked

The runner requests one WSE3 compile of `device/layout_halo.csl`, parameters width2/height2, fabric9x4 at offset4,1, channels1 and zero west/east buffers. Only a successful compile and recursive stored-image static/parameter gate admit one120second runtime session. Runtime content must report exactly two entrypoint calls, four owners and16,480 output words. A static failure, runtime failure, unexpected trace file or mismatched result count cannot pass.

The ELF helper's structural memory checks and placement limitations are retained. It checks stored allocated sections/PT_LOAD bounds and exact parameter echo; it does not require four distinct ELF filenames, prove coordinate encoding, certify stack safety or establish complete numerical coverage. The all-owner raw audit is a separate requirement.

The launcher creates an exclusive local capture, uses one SSH process with strict host checking and ConnectionAttempts=1, and has no retry branch. The actual embedded bootstrap parses successfully. It checks the exact package bytes and all archive-member paths before the fresh namespace is created. It starts one runner process/session, waits330seconds, then allows TERM30/KILL10. The runner's owned-group cleanup separately handles a terminated leader with living descendants and fails closed on census errors. A forced outer kill remains an adverse receipt, not proof that all descendants were cleaned up.

Inventory/streaming is bounded by a60second alarm and per-file/total return limits; exclusions retain hash/size/reason in the preserved inventory. Returned archive membership and every member hash are checked before exclusive extraction. Local SSH timeout attempts kill plus a bounded10second wait; termination ambiguity is saved and cannot initiate another connection. Runtime trace/log termination thresholds are sampled, not hard disk quotas. The VM memory/disk preflight is headroom only, not a guaranteed peak-memory cap.

## Tests and limitations

`evidence-v2/result.json` records **12 tests passed**. The tested paths include normal/failed compile-memory-runtime chains, exact parameter types, actual bootstrap normal/TERM/KILL cases, single transport and replay refusal, timeout with bounded reaping, ambiguous local kill, unexpected surviving descendants, census failure escalation, trace/log limits and the explicit start cutoff.

The existing reviewed watchdog test class was reused without importing its former driver or loading its fixture. Its only bound adaptation was750→330seconds. The prior source hash and current test hash are recorded in the receipt. Every process launch was mocked. The prior eleven-test receipt is preserved; the final run adds the cutoff test and makes normal tests independent of the wall-clock date.

Final test active wall0.1202564seconds and CPU0.109375seconds; the earlier preserved run used wall0.1259178seconds and CPU0.109375seconds. No operation, numerical accuracy or actual compiled-memory result is claimed here. Source, fixture, package and actual device gates remain separately accountable.
