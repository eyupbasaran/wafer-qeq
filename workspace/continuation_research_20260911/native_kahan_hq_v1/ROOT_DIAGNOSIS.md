# Runtime timeout: supported diagnosis

The sole operation failed. Compile passed in 32.2321234 wall seconds, and the
pre-runtime static gate checked 78 stored ELFs (64 compute images), with the
largest low-memory endpoint 35,952 bytes. This does not certify dynamic stack,
all loader semantics or a full solver fit.

Runtime reached its 240-second execution budget. TERM and KILL were used, and
the recorded runtime group was confirmed terminated without recorded errors or
live descendants. Runtime wall time including shutdown was 250.1268517 seconds;
the complete local launch took 287.547 seconds. SSH returned the preserved
evidence successfully. Bootstrap exit 2 correctly propagated operation failure.

## What the preserved logs show

Three full post-call archives and local protocol-validation files exist for
s, t and q, followed by epoch-04-before.npz. The fourth start call was issued;
its first blocking read (run_config) began at 17:04:26.671410 UTC and has no
completion record. No full capture.json, final result.json, matrix-after archive,
or successful SDK stop exists. The six-call acceptance contract is unmet.

The first three post-entrypoint run_config reads took approximately 36.55,
36.30 and 36.57 seconds. These are host blocking waits, potentially including
pending simulator work and transfer; they are not device-cycle measurements or
pure communication time. Epoch 4 reached that read after about 205 seconds of
host activity. The remaining budget was slightly shorter than these earlier
waits, before paying subsequent reads or calls 5 and 6.

This supports an underestimated whole-session budget. It does not prove epoch 4
would have completed or exclude a repeated-input/reset defect. A timeout alone
establishes neither deadlock nor an intrinsic Kahan performance limit. The
simulation log reports termination signals, not a captured fatal numerical or
fabric assertion. No trace files were returned/reported.

The 240-second bound was chosen too tightly for the observed work and evidence
volume. This is an experiment-design limitation. The bound must not be silently
extended after dispatch; this namespace is closed and no retry occurred.

## Limited use of partial evidence

An independent diagnostic audit may compare only the already saved complete
calls against the fixed host states. A partial numerical match cannot promote
this operation to PASS or validate repeatability, the final matrix echo, clean
SDK shutdown, full post-runtime qualification, or accepted performance. Raw
clock values remain diagnostic until the original complete gate is satisfied.

The next prospective operation needs a justified whole-session budget or a
separately reviewed reduction in observation-transfer overhead. No new remote
operation is dispatched by this diagnosis. Preserve the frozen source, partial
raw files and all adverse process records unchanged.
