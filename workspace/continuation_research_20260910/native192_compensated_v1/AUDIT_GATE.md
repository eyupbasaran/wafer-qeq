# Saved-evidence audit gate

10 September 2026, after the single device operation returned normally. The
local transport reports returncode0, timeout=false, elapsed342.125seconds.
The remote operation reports one compile, one runtime session, and protocol
PASS for all ten fixed epochs. These receipts precede independent arithmetic
validation and do not establish an accuracy improvement or solver speedup.

Run one local, saved-only audit under the existing local_once.py whole-child
120second CPU/wall watchdog. No SSH, SDK invocation, new arithmetic trajectory,
dataset change or device retry. Use fresh review/actual-run-v1 and
review/actual-v1 directories. Preserve an audit failure without relaunching.

Root reviewed the final audit entrypoint and its complete-capture tests;
the exact scalar oracle and stage replay were reviewed during preparation.
The final replay change clarifies that owner logs prove expected partial-value
multiplicities and observed addition order, not unique sending-PE identity.
Sixteen synthetic test groups passed before inspecting actual arithmetic.
The r=3 regression enforces one finalization-function invocation, not three.

Frozen SHA-256 identities:

- Package: 2e97151612818c6ba6680da67eb8779430ef495715bcce32d131a03351bc6020
- Retrieval manifest: a0dc7a5e5185e912f2f660d2672ea12742f76d6d67a6c7a5d977bdb6fb70f2cb
- Fixture manifest: 09aecea930efa714498ee051c46143e768b63abf1e92cbde154081f559fc3f47
- Driver: 5236faad1aa43a35e41320add6db716f350d234ec77b3dd1cf81f7ecd3e762e6
- Audit entrypoint: a23ab8df5abaa3574e68f25d9ef5111ac8536af7b3a9f4b59a7d8d0380097b84
- Stage replay: 25ec05ff364c6d5a34533bf866ccda5efd915c3b90665700522cb4d51b8e1f57
- Scalar oracle: 9ff00ce1a579dd4d09ebfd26f9091499b21e527e83f3f6b4d65f4b1615f86574

The audit checks package/return closure, every saved raw record, exact represented
input coordinates, independent FP32 stage arithmetic and same-root clock words.
It explicitly reuses the pinned driver's pure protocol validation and the
preserved ELF parser; those two components are not independently reimplemented.
Actual compensation is allowed to improve or worsen error without changing
the numerical contract or acceptance requirements.

## Late transport-review limitation

The frozen local launcher has an unbounded p.wait() after p.kill() in its timeout
exception branch. This invalidates an unconditional bounded-reap claim for that
failure path. The present transport returned normally in342.125seconds, with
timeout=false, so this branch was not exercised. The frozen launch files were
not edited in flight. Any future launcher must separately correct and test this
failure path before another operation. This does not authorize a retry.
