# Explicit failed-delivery closure, deferred

The original job has FAIL_RUNTIME/SDK−9, guard exit120 and no canonical receipt.
The separately delivered diagnostic digest is
8b3cdacdfc8c74a00ead6818f9df39a768f4eb7295da60a1cf5a6298c0d4f01d.
This source pins that actual successful failure-bundle capture and independently
rechecks all1058 preserved files. It does not reinterpret the original result.

This preparation performs no connection or guard action. After explicit approval
and review, the sole prospective command is `python -B close_failure.py
--diagnostic-sha256 <exact digest> --closure-approved`. A fresh capture-v1 prevents
reuse. One SSH process,180seconds, no retry. No new compute is authorized here.

The remote query first rechecks exact instance/boot, all stable original files,
package/failure records, absent canonical receipt/result, original guard ledger,
and no live original/foreign compute. It uses the installed pinned guard without
changing its code. Exactly one received(job, diagnostic_digest) attempt is followed
by exactly one cancel attempt. The exit120 and other jobs are preserved.

Cancel is in a finally block even if the received call times out, returns bad JSON,
or fails validation. Both guard replies are captured inside the remote process;
no SSH stdout is emitted until after cancellation. SIGHUP, SIGTERM, SIGINT and
SIGALRM are deferred through this at-most40-second section, whose two child calls
have separate20-second bounds. Deferred signals are restored after cancellation.
A machine crash, external SIGKILL, or failure of the cancel command itself cannot
be guaranteed away; such outcomes remain failed/uncertain and are never retried.

After cancellation the query rechecks original files and process census. Success
means explicit failed-evidence delivery acknowledged and VM shutdown unarmed.
No canonical receipt is created and no original namespace file is changed. No
scientific acceptance or numerical result is claimed. A lost final SSH reply does
not suppress cancellation; it leaves local closure confirmation uncertain.
