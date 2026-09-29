# Compensated repeat compile control: local readiness

The adapter and all nineteen bounded offline tests pass. No SSH, compiler, runtime, scientific rerun, cleanup, shutdown, or actual preparation was performed here. The complete deterministic adapter diff is retained in `changes.diff`.

The candidate is the preserved three-call source manifest `8f8033d971a26f51bfbb23bf6ed1dcc7bde3defd17363f017df6882e1d578d7a`. Its parent is the qualified single-call compensated source manifest `e6007810ac7954271b0271b48158315fbec6bda843fadb954386849a8e76f5f7`. Only the two admission/comment files differ from that parent; arithmetic, per-call reset, protocol and routing remain unchanged. All 1,000 initialized matrix source files are byte-identical. This compile is preparation for a later q55/q48/q55 three-call reset test, not an execution of that test or a solver qualification.

The adapter derives from the tested matched-ordinary compile controls. It retains one compiler invocation capped at1,200 seconds, `--max-parallelism=2`, the40×25 mapping with47×27 fabric, exactly1,000 compute ELF images, the48,128-byte static-end ceiling, the1,024-byte reserve and the original initialized-coefficient ELF checks. It retains complete retrieval custody, explicit acknowledgement and shutdown-disabled guard behavior. No numerical reference or runtime driver is in the compile package.

The new remote namespace is `/home/ubuntu/qeq-compensated-repeat-spmv-20260923-compile-v1`; the job is `qeq-compensated-repeat-spmv-compile-v1-20260923`. The output location remains `attempt-v1/retrieved` with the established compile artifact names. Successful operation status is `PASS_COMPILED_COMPENSATED_REPEAT_OPERATOR` and runtime_sessions_requested remains zero.

Preparation requires `control.py prepare --prior-receipt ACTUAL_SHA256` after the matched ordinary q55 runtime finishes and its exact receipt is acknowledged. The predecessor is fixed to local `matched_ordinary_checkpoint_screen_v1/runtime_control_v1`, remote namespace `/home/ubuntu/qeq-matched-ordinary-checkpoint55-20260923-runtime-v1`, and job `qeq-matched-ordinary-checkpoint55-runtime-v1-20260923`. The supplied actual receipt, all retrieved bytes, result, intent and ACK are checked and then frozen. A numerical rejection of that ordinary control can be valid evidence; an incomplete transport, failed runtime custody or missing ACK cannot authorize preparation.

After root review, the existing modes are `prepare`, local `review`, one `launch`, local `ack-review`, and one `ack`. No predecessor hash is guessed and there is no automatic retry. Tests used synthetic temporary predecessor records; those are not actual launch authority.

Frozen source identities:

| File | SHA-256 |
| --- | --- |
| derive.py | `0f29b53b0eed84d6e816005f67f07599a305842d9aa8e4b9d17e866682ecaa30` |
| control.py | `66c9c2a295e7d99b5693674a1b6b0d3458651fb69598dc60a2b7bd27b28cf302` |
| remote.py | `30ef58b1c0b62c629847f0dc7e1d64564259778dffcc874d9f5e9da69a77671f` |
| test_control.py | `37dc9d8f160f392044f9f2ec2a3df71c5ac93fd058794370a9510f97ac3ed17b` |
| changes.diff | `6425d385be17e08e710fe498e63e696d43d84309ed2fa21cc209c3479531387c` |
| tests-v1/result.json | `ec429a61087f848aed9343b54bc220da98fc3f3b8dd2cccbc0c9f9e84c4eea24` |
