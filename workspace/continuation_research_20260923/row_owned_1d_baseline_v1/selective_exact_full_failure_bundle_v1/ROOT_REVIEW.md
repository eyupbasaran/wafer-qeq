# Root review and completed failure-evidence delivery

Reviewed 23 September 2026, approximately 05:50 UTC. Root read the complete collector, remote query, twelve synthetic tests, inherited safe unpacker and installed guard source before the single retrieval. No remote mutation or numerical rerun was performed.

The sole read-only retrieval completed successfully in 33.672 seconds. It preserved 1,058 original files totaling 122,755,312 bytes, plus a separately typed diagnostic manifest. The diagnostic manifest is 538,240 bytes with SHA-256 `8b3cdacdfc8c74a00ead6818f9df39a768f4eb7295da60a1cf5a6298c0d4f01d`. The local capture result SHA-256 is `ad0e3ce82e33dbb3483e25d939ca19e822fad456e821755513d945964970fb4b`.

The preserved record is still FAIL_RUNTIME, SDK return code -9, known terminated, monitor error BrokenPipeError, timeout false, and no completed terminal readback. The guard remains awaiting_results with exit120. The original FAIL_TRANSPORT, original missing canonical receipt and failed read-only recovery remain unchanged. Successful delivery here means only successful delivery of failure evidence; it is not canonical recovery or scientific acceptance.

Root additionally inspected the returned simulator log and final host-log lines. The host remained in its first final D2H request. The simulator log ends with signal15 at diagnostic cycle positions 1,328,689–1,328,690; the inspected log contains no explicit assertion/fatal/error message. Those positions do not establish completed iterations, useful progress, convergence or a device-performance result. They must not be presented as measured solver cycles or extrapolated into an exact completion time.

No guard acknowledgement has occurred. A separately approved failure-delivery closure must use the diagnostic manifest explicitly, retain exit120, preserve all other jobs, and cancel shutdown intent. The old canonical-recovery ACK and successor gates remain inapplicable. The requested approval was still pending at this review; do not treat retrieval success as that approval.

The VM remains on. No new compiler or simulator was started. Preparation of a disconnect-safe transport is local source work only until its qualification and operation-specific admission are reviewed.
