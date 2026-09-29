# Native scalar checkpoint: strict bitwise qualification failed

11 September 2026. The native operation completed successfully, but the
prospectively required exact arithmetic gate failed. The first observed
discrepancy is the numerator square root on input B. All preserved evidence and
earlier versions remain intact. No native or actual-data operation was retried.

| Check | Outcome |
|---|---|
| Reproduce original 267 saved checkpoints | PASS: all original scalar/vector bits and decisions |
| Independent integer replay of proposed host association | PASS: all 267 model states |
| Saved-schedule acceptance agreement | PASS: 60 accepted, 207 rejected, zero changed decisions |
| Native transport, compile, runtime, retrieval | PASS: one SSH, one compile, one simulator session |
| Native protocol and reset | PASS: A,B,A; exact repeat of A |
| Native exact arithmetic | FAIL: two scalar fields on B differ by one FP32 step |
| Complete checkpoint / full solve / speedup | Not established |

## What the native experiment established

The 8x8 scalar-only binary consumes saved corresponding q, Hq and chi for 3,000
entries. Each PE owns 47 slots except the last PE's 39 valid entries. Eight input
padding slots are positive zero and excluded. Three packed SUM3 calls compute
the twice-projected gradient and chi, charge statistics and squared norms.
Charge projection and H multiplication are outside this binary.

A is reliable-1009-02, the originally accepted checkpoint closest to the
threshold. B is hybrid-1010-03, the originally rejected checkpoint closest to it.
This original-metadata rule was frozen before the shadow replay. A,B,A tests two
boundary stress inputs and a repeated reset; it is not broad native coverage.

For all three native calls, every saved vector, local sum and global sum matches
the independently correctly rounded FP32 model. All four acceptance flags match.
A and its repeat match every scalar bit too. On B, only numerator `num` and
relative residual `eta` differ, each replicated on 64 PEs: 128 mismatched words
out of 86,976 numerical words compared. These replicated words are not 128
independent discrepancies.

| B scalar | Native bits | Correctly rounded model bits |
|---|---|---|
| num | 0x38854d50 | 0x38854d51 |
| eta | 0x350a6383 | 0x350a6384 |

The numerator sqrt input is identical, `0x318ad2da`, and all preceding means and
global packets match. The first observable divergence is therefore the
`sqrt32`/SDK sqrt boundary. The evidence does not isolate SDK implementation
from compiler lowering. Eta receives the changed numerator, so its discrepancy
does not independently establish a division defect. Native eta is
5.155381472832232e-7 versus model 5.155382041266421e-7. B remains rejected by the
fixed FP32(5e-7) threshold. No tolerance was introduced to turn this failure into
a pass. See review/DIAGNOSTIC.md.

## Host scope and the q/Hq dependency

The host replay covered all 267 saved checkpoints from linear-q, hybrid and
reliable auxiliary arms, steps 997–1016, including rejected checkpoints. The
independent integer implementation reproduced every proposed intermediate,
scalar and decision. Neither preparation nor audit applied H, solved a system,
generated a reference, or reconstructed a new iterative trajectory.

A separate charge-projection diagnostic changes 2,000 q entries in exactly one
case, linear-1006-00. That changed charge is never paired with its old Hq. A
complete native checkpoint must recompute Hq after projecting its actual charge.
The unchanged decisions on fixed saved q/Hq do not qualify a changed solver path.

## Lifecycle and measurement limits

Compilation took 15.7353 seconds, the simulator session 219.9126 seconds, and the
complete local launch 241.2660 seconds. These are orchestration wall times. All
command, bootstrap and transport receipts show clean exit 0, known termination,
no timeout, forced signal, cleanup or remaining owned non-zombie descendants.
The driver completed SDK stop. This is not a global VM-idleness claim.

All 129 returned files and 128 indexed hashes agree with the returned archive;
there are no excluded files or simulator traces. All 78 original ELFs, including
64 compute images, remain unchanged; three generated auxiliaries are inventoried.
Maximum original static low-memory end is 35,952 bytes. Dynamic stack and
generated-loader semantics are outside that static-fit claim.

Each call records 69,068 instrumented same-root cycles. The interval includes
READY release, preparation, denominator setup, scalar math, observations and DONE
gather. It excludes Hq and is neither a full checkpoint nor pure math timing.
The three calls are one session, not independent performance repetitions. Their
timing cannot be combined with the earlier differently mapped 192-row Hq test
to claim full-water latency or a solver speedup.

## Critical interpretation and next step

This is useful implementation evidence: the reduction and projection path agrees
on the tested native inputs, and the remaining first divergence is localized.
It is not a performance improvement, a new chemistry result, or a publishable
advantage by itself. A one-step sqrt difference that leaves these decisions
unchanged does not show the QEq algorithm is invalid; it disproves this test's
stronger bitwise-equivalence requirement on B.

Before assigning a general error bound, inspect the supported native sqrt
semantics; two observations cannot establish such a bound. Any subsequent
arithmetic/endpoint contract must be prospective, explicit and independently
checked. Preserve this strict failure. Avoid spending an open-ended campaign on
making every scalar bit match the host unless the solver's accuracy needs it.

The next useful engineering deliverable is the full-frame structural fit and
ownership decision in NEXT_INTEGRATION.md, followed by one complete resident
accepted solve if feasible. The full frame's matrix values alone exceed the
combined memory of this scalar-test 8x8 geometry. Do not repeat unchanged
microkernel timing gates or infer a native iteration count from the host runs.

## Main evidence identities

- Host preparation: cd8eca40f0321e1279717da0e0246681630b80bbafd6fa3aa4ab582fc7dbcc51.
- Independent host audit: 6c1fd43a76ae7b6b445ba511fb586ef178f897bc3656268282b60dde12da56bc.
- Frozen package: 76,336 bytes; 334c827adebd60516a2771e44220e61b31e7d7a18f848cb278f7161ca7a0cf7b.
- Native exact audit: c80e9ff54229675f64ed6be00443d363b10a64b6530f22eb9fee5e46f29ab12b.
- Native audit outer: 8319ad6fa6898a6f7bfea4e96ff31101d86bc85d5104fc14ef6c095cfe60de6e.
- Infrastructure audit: 0ce819982fdb9d2da733c1c3601dcc863eb41c2f154f0449da48e907cf4ad54a.

The numerical audit finished cleanly in 0.4301 seconds with exit 2 reporting the
actual exact-bit failure, not an interrupted audit. The infrastructure audit
passed in 0.2909 seconds. This unit leaves no owned local/native operation running.
The VM was not shut down; no files were cleaned up.
