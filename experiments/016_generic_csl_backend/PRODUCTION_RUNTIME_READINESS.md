# Experiment016 production runtime readiness boundary

Status: **hard-disabled** (`PRODUCTION_RUNTIME_READY = False` in both parent
and child).

The local skeleton specifies a request/response schema, same-child phase
order, one-shot campaign claim, delimiter-safe fixed mounts, literal
environment, and POSIX process-group deadline. Its responses are
diagnostic-only and bind the canonical request SHA-256 plus nonce. No response
type can set execution or timing eligibility.

The following remain blockers to any production-readiness change:

1. Replace pathname check-then-open operations with a Linux/POSIX
   descriptor-relative design: trusted root directory descriptors,
   `openat`/`openat2` containment, `O_NOFOLLOW`, inode/device binding,
   descriptor-relative exclusive claim creation, and directory `fsync`.
   Current regular-file reads compare `lstat` with `fstat`, but parent and
   child directory traversal is not inode-pinned end to end.
2. Freeze the genuine in-container SDK Python entrypoint and digest, the
   Apptainer binary/version/digest, image digest, adapter source closure, and
   exact child argv. The current child-Python value is explicitly a candidate.
3. Authenticate the child interpreter and SDK module closure from inside the
   same child. Environment cleaning and a pinned-looking string do not
   establish interpreter or module identity.
4. Implement and independently test each process-local
   audit-materialize-lineage-verify-audit-untimed-final-audit capability
   transition. Serialized request or response bytes must never become launch
   authority.
5. Validate process-group behavior on the actual Linux host, including
   descendants that retain pipes, ignore `SIGTERM`, flood either stream, or
   exit the leader early. Non-POSIX supervision fails closed.
6. Bind the final adapter and tests to a clean immutable Git commit and
   external timestamp. Readiness is a reviewed source-state decision, not a
   caller flag or environment variable.

Until all items are frozen and the hard gate is changed in a reviewed commit,
the adapter establishes no compiler, simulator, WSE-3, execution, timing, or
performance evidence.
