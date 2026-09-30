# Restoring the saved host replay dependencies

This is a packaging repair, not another numerical experiment. The frozen
[host recurrence result](../host_recurrence_replay_20260930_v1/RESULT.md) is
unchanged. A Git clone is the readable catalog, not the complete raw archive.
The first repository-only reconciliation failed on a missing initialization
file; its original capture is retained here in `initial-repo-failure/`.

All 949 missing scientific dependencies already exist in the two private E1/E2
Release ZIPs. None was lost, and no new large archive is uploaded. The 1,638
source paths total 1,243,026,962 bytes; their unique content totals 480,548,727
bytes. This helper deliberately preserves all original paths rather than
changing the frozen replay to a deduplicated layout.

## Retrieve and prepare

Use a checkout containing this directory and the original frozen host replay.
Authenticated access to `eyupbasaran/wafer-qeq` is required for the downloads;
the Python materializer itself has no network access and uses only the
standard library. Do not run any historical experiment launcher as part of
retrieval. Commands below assume the repository root is the current directory.

```text
gh release download research-fsai-reuse-e1-2026-09-29 --repo eyupbasaran/wafer-qeq --pattern QEq_FSAI_REUSE_E1_COMPLETE_20260929.zip --dir downloads-e1
gh release download research-fsai-cho-e2-2026-09-29 --repo eyupbasaran/wafer-qeq --pattern QEq_FSAI_CHO_E2_COMPLETE_20260929.zip --dir downloads-e2
python -B workspace/host_recurrence_dependencies_20260930_v1/materialize.py --repo . --e1 downloads-e1/QEq_FSAI_REUSE_E1_COMPLETE_20260929.zip --e2 downloads-e2/QEq_FSAI_CHO_E2_COMPLETE_20260929.zip --output restored-host
```

Use **new** download/output directories. The ZIPs together are 1,224,237,679
bytes (about 1.22 GB). Restored files are 1,243,480,405 bytes (about 1.24 GB),
excluding the small receipt and filesystem overhead. Allow approximately 2.6
GB beyond the existing Git checkout. No full 18.57 GB historical archive is
needed for this check. For reading only, inspect the result and addendum in
GitHub: no binary download is necessary and no large upload to Pro is needed.

The helper pins the two whole ZIP digests, their internal manifests, the
original replay result and its 38-file study manifest. It restores 1,642
dependencies (1,638 original science identities plus four synthetic-test
sources) and 38 frozen study files. Every output is read back and SHA-256
checked. Only explicitly selected regular members are streamed; no
`extractall`, overwrite, shell execution, solver execution or automatic retry.
The output must be fresh. If interrupted, keep its partial files for diagnosis
and use a separately chosen fresh directory after resolving the cause.

## Check the restored saved evidence

The population/custody reconciliation requires only Python 3.11's standard
library, not NumPy, SciPy or the Cerebras SDK:

```text
python -B restored-host/host_recurrence_replay_20260930_v1/reconcile.py restored-custody-check
```

Optional **synthetic-only** arithmetic tests require NumPy and SciPy:

```text
python -B restored-host/host_recurrence_replay_20260930_v1/test_replay.py
```

These two commands passed in the separately restored local tree. The custody
result's non-timestamp fields match the original reconciliation. Nine new
packaging tests also pass, including path, duplicate-member, symlink, hash,
size, case-collision and overwrite rejection. The restored synthetic suite
passes all seven original top-level tests. See `VERIFICATION.json` and the
captured outputs; neither is an external fresh-clone replication.

**Do not use the historical `supervise.py` command as a current run request.**
Its original campaign wrapper remains time-bounded and Windows-specific.
This repair does not remove its deadline, rerun the 216 real arithmetic
trajectories or authorize native/VM science. Future numerical reproduction
needs a separately reviewed run wrapper and the original arithmetic contract.
No requirements have been weakened to make the packaging check pass.

## Limits

Local existing ZIP bytes were used for the restore. Fresh GitHub API asset
size/digest/state was checked separately; the ZIPs were not downloaded again.
The test is same-author local restoration and custody verification, not an
external reproduction or proof of all archive contents beyond the selected
files. Frozen original sources and evidence remain unchanged. Redistribution
permissions are unresolved; this remains in the existing private repository.
Scientific claims, failed performance gates, native-fit failures and lack of
a demonstrated publication-quality method are unchanged.
