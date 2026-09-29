# Root prelaunch review, 28 September 2026, 15:12 UTC

Reviewed the full prospective plan, implementation note, operator hook,
candidate driver, nine-group synthetic test source/result, input freeze and
the complete unchanged qualified recurrence before either water arm ran.

The constructor hook injects the preconstructed inverse and its actual FP32 w
once, then restores the original class. Both arms retain the same recurrence,
H arithmetic and checkpoint/restart policy. Every H has an immediately preceding
iteration/checkpoint guard; the 400-H cap includes initial and explicit checks.
The fixed factor uses separately rounded ascending-column products and sums;
its transpose contains identical coefficient bits. Setup w costs two products.
No reference archive is opened or hashed in the pre-candidate freeze loop.
Both candidate states are durably saved before posthoc reference access.

GO for exactly one local 180-second-bounded pair using freeze SHA256
085e24a06c289dee65b83a0d4834646433d5b75a66ad9fc7fa0c9d031a1c88cc.
This grants no native launch, parameter tuning, repeated attempt, or sequence
campaign. Independent saved-output checks remain required after execution.
The earlier FP64 21-H gate failure is preserved unchanged.
