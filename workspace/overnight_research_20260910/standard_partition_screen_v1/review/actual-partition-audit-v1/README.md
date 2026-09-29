# Failed tiny qualification: independent evidence review

The operation failed during the tiny preflight. No source partition is available. The independent audit passes the integrity and failure-classification checks; it does not turn the operation into a successful partition qualification.

All27 returned files and3,651,125 bounded returned bytes authenticate to the reviewed package and retrieval inventory. The extracted wheel's complete file set matches the software manifest. The tiny subprocess returned2 after0.722310001 seconds. Timeout, memory/output limits, monitoring, termination, surviving-descendant and outer-watchdog flags are all clear. The runner itself returned0 after recording `FAIL_TINY_QUALIFICATION`.

The only tiny-output artifact is `result.json`, containing `FAIL_PARTITION_PREFLIGHT` and `RuntimeError('Caught an unknown exception!')`. There is no software-qualification record, per-call directory, intent, original labels or source case-output root. Authenticated source order places the failure before a graph-partition call: each `run_one` creates a directory and intent before its native call, and no cleanup occurs. The saved source-case ledger remains0 calls /0 seconds /900 seconds remaining. Successful module/API qualification itself is not evidenced.

The intentional `default._get(40)` check in `qualify_api` is a plausible cause. Its handler expects `ValueError`; the tagged C++ bounds implementation throws a dynamically allocated exception pointer, which can be reported by the binding as the observed generic `RuntimeError`. The capture has no traceback, so the exact failing line is unobserved. [Pinned C++ bounds check](https://github.com/inducer/pymetis/blob/v2025.2.2/src/wrapper/wrapper.cpp#L55-L60).

Our prelaunch source review did not flag this exception-translation risk; the real tiny preflight exposed a gap in its fake-API model. A fresh correction should narrowly recognize the known boundary-probe translation, keep unexpected exception texts fatal, and preserve future tracebacks. The exact graph, objectives, seeds, source-case count and software package should remain unchanged. A new operation needs its own reviewed namespace; neither remote nor within-operation retry belongs to this failed capture.

Four synthetic audit controls passed before the sole actual audit. Auditor SHA256: `aa179acadce60568d53cfd1272d12f2b6e211860bb015dc7cf4d60654a679786`. Result SHA256: `26288b364bef9b2067532f85a5b9531ecdf5be951a43d47bc439c953106847e5`.
