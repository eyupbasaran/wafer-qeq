# Root launch review

- Authorized phase: local first-four-hour preparation/E1 only.
- Phase start18:24:07UTC, deadline22:24:07UTC on29September2026.
- User-facing prelaunch notice sent before invoking the candidate supervisor.
- Actual owned candidate PID41280, started18:45:41.456468UTC.
- Exact source/input freeze SHA256:
  `67923d4018b851189cb41181476b06b31ce8ada32c12a7ede5c7a85d05bd0514`.
- All20 solver-only bundles passed original manifest identities, exact represented
  symmetry and exact FP32 reciprocal-B checks. No reference vectors read in preparation.
- Prior independent FSAI audit bound to its preserved result and freeze; all prior
  frozen source/input identities checked unchanged. No prior solver rerun.
- Seven synthetic regression groups passed; timing wrappers preserved original
  numerical traces bit-for-bit, including restart/cap paths.
- Independent synthetic auditor tests passed. Actual synthetic Jacobi/FSAI complete
  traces passed the auditor, and a corrupted factor intermediate was rejected.
- Intentional timeout fixture was killed by its owning supervisor, with known
  termination confirmed. This was not a scientific failure or a scientific rerun.
- Root reviewed candidate, supervisor, preparation, independent auditor, aggregation
  and protocol source. Independent local review found no additional consequential
  candidate defect; auditor limits remain explicit.
- Launch envelope1200s plus separate960s audit fits the remaining phase with
  more than three hours of margin. Internal1140s, active-child1170s, cleanup15s and
  wrapper reserve15s. No cap was extended and no result-driven narrowing allowed.
- One local campaign only. No SSH, remote science, VM state change, native simulator
  or physical WSE. No old job recollection or ACK.

This record confirms admission, not successful execution or numerical acceptance.
Terminal campaign/supervisor records and the independent audit control those claims.
