# Deferred runtime

Source and mocked tests only. Root performs any later preparation/dispatch/collection/ACK. The strict-progress compile is a prerequisite; no compile receipt is invented here. Keep the VM on and shutdown unarmed. Runtime 6600 / runner 6780 / outer 6840 seconds, with absolute deadline 2026-09-23 19:00 UTC.

After actual compile success and ACK, prepare the input-only fixture, then `prepare_outer.py --compile-receipt-sha256 ACTUAL --runtime-seconds 6600 --fixture-manifest-sha256 ACTUAL`. Review the generated `launch_once.py --review` before the single `--launch-approved`. Later queries use `--progress-read-only` or `--collect-read-only --wait-seconds N` (0..1500). Exact ACK and `finalize_outer.py` are separate. No automatic retries or launches occur.
