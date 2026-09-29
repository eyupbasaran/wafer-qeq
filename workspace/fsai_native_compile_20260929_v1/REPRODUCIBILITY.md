# E3b evidence reading and safe local reproduction

Start with `RESULT.md`, then `terminal-audit-v1/result.json`. Failed v1 and
uncompiled v2 are intentionally separate. All files under this namespace,
including the small package/evidence archives and exact captured remote
scripts, are preserved in the Git-readable incremental catalog. No large new
archive download is required. `SHA256_MANIFEST.json` binds exact file bytes;
the separate publication-operation namespace is excluded from that self-freeze.

With the preceding E2/E3a inputs available at their original workspace paths,
the following are **local source tests only**, requiring Python 3 and NumPy:

```text
python -B fsai_native_compile_20260929_v1/test_source.py
python -B fsai_native_compile_20260929_v1/test_pointer_candidate_v2.py
```

Expected: 6 and 8 tests respectively. These tests do not invoke CSL, SDK,
SSH, simulator, QEq or a factor numerical solve. Historical E2 binary inputs
remain available in the separately preserved E2 release. A missing dependency
must fail rather than silently recreate the factor.

Do not rerun the exclusive-output generators/auditor into this frozen namespace.
For an independent audit, use a fresh output namespace and preserve the original
manifests. No result should be upgraded solely because a local test passes.

`compile_once.py` and captured bootstrap/ACK sources are operational evidence,
**not instructions to run now**. Their dates, one-shot directories, job and
namespace are consumed. Do not relaunch, recollect or re-ACK the completed job.
The compiler package contains sources and support scripts, not an SDK image
or SSH private key. Stored key paths and host/instance IDs are provenance only.

Custody verifies receipt bytes and terminal ownership; it does not establish
scientific correctness. The compiler diagnostic is conclusive for the observed
v1 type rejection; the proposed v2 remedy still requires a fresh compiler gate.
