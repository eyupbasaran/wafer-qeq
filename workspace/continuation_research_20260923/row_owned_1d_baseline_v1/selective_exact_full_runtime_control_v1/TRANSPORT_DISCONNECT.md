# Original cold solve: transport disconnected, remote operation still active

This note supersedes SESSION.md's instruction to poll terminal53952. The terminal ended with exit1; the sole SSH process returned255 after1086.266 seconds. Its preserved `runtime-v1/stderr.txt` records `client_loop: send disconnect: Connection reset`. The original `runtime-v1/result.json` remains `FAIL_TRANSPORT` and must not be overwritten or relabelled. No experiment was retried.

The last original local progress record was1028.859 seconds, still waiting at the first final readback. That observation does not establish numerical progress or deadlock.

A separate read-only AWS status capture at `../selective_exact_full_transport_status_v1` confirmed that instance i-05427334d0e0bf830 was running at13.60.34.91. One separately captured read-only SSH diagnosis at `../selective_exact_full_transport_diagnosis_v1/capture-v1` then authenticated the exact package manifest and observed the original remote operation still active. Diagnostic stdout SHA256: `e33bfcc33ea3b3aaa81db69e33fc65924d9f901b1727b948bd790a7e1656df16`.

At that diagnostic snapshot, remote runner18250 and SDK Python18300 were alive; the saved runtime process-group owner was18251/start_ticks5183964. The guard retained this job as active, shutdown requested=false and deadline_uptime=null. No operation.json, runtime.status.json, output/result.json or retrieval-manifest.json existed yet. The diagnosis performed no remote writes, runtime invocations, compiler invocations, acknowledgement or shutdown.

Do not launch another compute job while this operation is unresolved. A separate read-only evidence recovery may wait for and retrieve an **existing** receipt from the original bootstrap. It must preserve the original failure and use a fresh local destination. A surviving runtime does not guarantee receipt publication: the bootstrap must also survive and finish its own bounded finalization. Missing receipt is not permission to manufacture one, change the guard ledger or rerun the solver.

Even if evidence is recovered, native acceptance still requires an explicit provenance/custody join, separate acknowledgement and the unchanged independent terminal/endpoint audit. No native full-solve success or end-to-end speedup is established by this note.
