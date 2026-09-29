# Read-only recovery of an existing runtime

The original full-solver transport failed with SSH return255 after1086.266 seconds. Its original `runtime-v1/result.json`, SHA `54b1630bf5e45b1ce35943be4efb3ffda7f33dd809ae6e9dd787aa9e5421b330`, remains immutable and remains a transport failure. A later read-only diagnostic observed the existing remote runtime still active. This does not establish a scientific result or eventual completion.

This source prepares one new read-only SSH connection to the same host and namespace. It does not create a new runtime session, invoke packaged scripts, compile, inspect unrelated namespaces, call the guard, mutate remote files, create a receipt, clean up or shut down the VM. Files are read only; the return archive is assembled in memory. The exact old intent, original failed capture, original bootstrap and original package preparation are pinned before connection. The remote existing package-manifest must match the original intent exactly.

The observer waits for the original bootstrap to publish `retrieval-manifest.json`. The wait is bounded both by an explicit shorter `--wait-seconds` limit and by the original intent's absolute `deadline_epoch`; reconnecting cannot extend that publication deadline. A partial JSON file is treated as unfinished publication. Two matching parseable byte observations are required before retrieval. This polling is observation of the same running job, not an execution retry. The separate transfer budget is600 seconds.

After publication, the observer validates the existing terminal receipt, closed non-temporary inventory, regular paths, bounded sizes and hashes. Every existing file is hashed as it is archived, then independently rehashed in a post-read pass; receipt bytes must remain unchanged. Temporary trace payloads are never retrieved. A successful read creates an exclusive local `recovery-v1`, unpacks through the unchanged archive verifier, and replays the unchanged original `verify_return` against the exact original intended package. Original terminal failures can be preserved as recovered evidence. Neither retrieval success nor native execution implies accepted science.

Receipt creation belongs to the original bootstrap, after child termination and `guard finish`. If that bootstrap is dead or cannot finish, the running child alone cannot publish the receipt. This tool cannot repair that situation under its read-only scope. Missing or unfinished receipt publication ends with a recovery timeout; it never manufactures custody or reruns the experiment. Parent diagnosis of bootstrap survival is a separate operation.

No actual recovery connection is authorized by creating these source files. After parent source review, the one-shot command is:

```
python -B recover.py --wait-seconds <bounded-seconds> --recover-approved
```

Any failed recovery attempt is preserved in the new directory and is not automatically retried. No automatic ACK or finalizer is included. Those require separate reviewed adapters that explicitly consume `recovery-v1/retrieved` and its recovered receipt while preserving the original failed transport. Existing controllers that only admit the original successful capture must remain blocked until such an adapter is reviewed.
