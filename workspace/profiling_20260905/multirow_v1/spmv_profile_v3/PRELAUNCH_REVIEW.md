# Caller-side raw-SpMV source review

Source review: passed. This is an offline source review, not a claim of compiler
fit, runtime correctness, preserved inlining or acceptable timing perturbation.

The root reviewer read the generator, its complete 14-test suite, transport,
campaign and qualifier. An independent reviewer compared all 40 existing PE
functions: only the four specified prepare_* callers and start_solve/finish_run
change. Removing each caller's two marker calls restores its original body.
The complete fused_spmv function and the other 33 unchanged functions, including
the three probe functions, match the normalized frozen source. Reversing all
anchored substitutions reconstructs that source byte-for-byte.

DECLARATIONS, ENTRY and EXIT match the frozen v2 generator. Moving the markers
back into fused_spmv reconstructs the exact accepted v2 PE hash. The layout is
also byte-identical to v2. No scientific operation, collective, guard or stopping
setting changes. There are four active call sites and one unchanged probe site.
The bounded raw recorder retains 55 records and flags overflow without an
out-of-bounds write. The version-1 raw ABI and version-2 decoder are retained.

The measured envelope includes the begin-helper tail, local SpMV call/return,
and finish-helper work before its timestamp. Six record stores follow the end
timestamp. OFF helper calls remain in source even though their bodies have no
timestamp/record effects; their binary removal is not assumed. OFF/original and
ON/OFF calibration and the two-point cross-geometry gate remain mandatory.

An independent transport reviewer read the complete manager and tests, passed
20 mocked tests and checked the actual preserved prerequisite files read-only.
The exact v2 analysis and independent-check hashes match. Their diagnostic-only
status and failed cross-geometry gate remain required, with the other four gates
true. The macro primary/check binding passes with every attribution gate true.
Both remote-root literals use the fresh v3 namespace. No-clobber intent, one
launch transport, no automatic retry, process census and Python -O rejection
remain in place. The driver, campaign and primary analyzer are byte-identical
to v2. The pure timing validator changes only its boundary-description text.

The root's combined provisional local suite passed all 116 tests. The exclusive
OFFLINE_QUALIFICATION.json will bind final sources and the five test logs before
packaging. No test performs a real deployment, compiler or scientific run.

Generated PE SHA-256:
757fb8ea80cb158dfb0c7a0ea0fe9003217fe34dd5c77e2451252266e82b425a

Generated layout SHA-256:
34b77b75db8d89542422f832878f1d62e2f21d538a42ca0dd0b4db79df87e736

The operation remains four compiler builds and eight simulator captures on the
existing frozen problem. The 48-hour effort, new data, cleanup, external report
sending and physical execution are outside this campaign.
