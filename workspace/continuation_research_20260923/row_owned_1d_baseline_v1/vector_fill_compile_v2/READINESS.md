# Corrected fresh vector-fill compile

The original v1 dispatch failed its predecessor check before remote namespace creation.
The preserved read-only diagnostic proves the failed namespace and job are absent,
all existing jobs are received, no compute is live, and shutdown is unarmed.
This new v2 operation uses a fresh namespace and job. It is not a retry inside v1.

Both generated control and lifecycle import the same local `derive.py`. The lifecycle
test executes the actual `launch` function into a captured-stdin process stub and
checks the prior job, namespace, receipt, new job and namespace, package manifest,
and detached acknowledgement. A negative test recreates the old split-import error.

The candidate, matrix, arithmetic, timing, full 1000-image CSR/memory gates, 1200-second
compile limit, two workers and 1440-second outer limit are unchanged. Actual component
v4 receipt plus exact ACK and the pinned read-only failure closure are required.
Neither the generator nor its tests invokes SSH, compiler, simulator or a science run.
