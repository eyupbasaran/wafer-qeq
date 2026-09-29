# Deferred native SUM calibration

Source and tiny/mock tests are complete. Nothing in this folder has prepared an
operational runtime, opened SSH, compiled, or invoked the SDK.

1. After the strict-full runtime is fully retrieved and acknowledged, run
   `scalar_sum_40x25_compile_v2/control.py prepare --prior-receipt ACTUAL_SHA`,
   then `review`. Parent owns the explicit compile launch, read-only collection
   and exact acknowledgement. Classified early-stop/failure is admissible only
   after complete custody and ACK.
2. After a successful scalar compile and exact ACK, run this folder's
   `prepare.py --compile-receipt-sha256 ACTUAL_SHA`. No receipt has a default.
3. Review `scalar_sum_40x25_runtime_control_v1/launch_once.py --review`, then
   explicitly dispatch once with `--launch-approved`. Collection uses
   `--collect-read-only --wait-seconds N`; progress-only collection cannot launch
   compute. The SDK has a fixed 1800-second cap.
4. Acknowledge the retrieved runtime SHA with the generated
   `acknowledge_once.py`, including timer cancellation. Then run `finalize.py`
   here to replay all raw wires and all1000PE outputs before native qualification.

Candidate-v2 manifest is
`5b26e9ede402833e7be498579cb81a3d38cca5afe7f293da0f47d6dbfdabed59`.
It preserves all four frozen CSL sources. Its only driver change admits shared
stored code images. Every stored image still passes the same memory and parameter
checks; logical PE coverage is established by runtime readback, not filenames or
the presently descriptive physical-address coordinate decoder.

Focused results: image-sharing tests3PASS; compile-v2 tests6PASS; runtime control
and raw-wire tests10PASS in `tests-v2`. Original candidates, controls and test
captures are preserved. Actual compilation, placement, runtime liveness and
measured SUM timing remain unproven until their respective native gates pass.
