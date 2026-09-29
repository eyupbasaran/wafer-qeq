# Descriptive SDK comparison, version 3

This is a producer-identity adapter for the unchanged descriptive v2 comparison. Version 1 and version 2 files are preserved. Version 3 is required because the actual SDK native audit needed a separately reviewed local read-bound correction for its frozen 75,433,069-byte launch source.

The new native auditor is `sdk_bridge_native_audit_v1/audit_native_v2.py`, SHA-256 `ddb1ff522ca711f5b6e58cf7127d27350c8c3be949365cd9863914359a3c7391`. That auditor executes the exact pinned original audit and wraps only reads of the two exact current bootstrap/launch-source paths. Each larger read must match the frozen byte count and SHA-256. Numerical, lifecycle, clock, receipt and actual-ACK gates are unchanged.

The comparison adapter SHA-pins `compare_diagnostic_v2.py` to `27be4f9db37475963caf3228f801d5e4ca13202e326b367f7139b2f3f5585307`. In memory, it replaces exactly one native-producer lookup path and changes only that entry in the base reader's producer pins. Every quality decision, threshold, release/ACK check, captured input/product/clock join, ratio, timing boundary and claim limitation remains unchanged. The output's source identities include the v3 adapter; its pinned predecessor is a transitive source dependency.

An actual final SDK native release produced by the reviewed v2 auditor remains mandatory. Missing release or ACK, a failed primary gamma117 gate, or changed custody evidence still prevents output. Legitimate secondary quality non-passes remain visible beside descriptive raw-cycle ratios, with quality qualification false. No case establishes an accepted-solve speedup.

Use the same arguments as v2, invoking `compare_diagnostic_v3.py` with a fresh output path. No simulator, compiler, transport, ACK, or scientific rerun occurs. Tests inherit all six preserved v2 cases and add exact source-delta, producer-pin, old-producer rejection and predecessor-mutation checks; synthetic release dictionaries stay in memory.
