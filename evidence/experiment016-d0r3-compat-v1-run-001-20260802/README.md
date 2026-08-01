# Experiment 016 D0R3 compatibility evidence

This directory is the compact Git custody set for the consumed D0R3
`run-001` attempt. The retained result establishes only that Cerebras SDK
2.10 accepted the exact independent 1x1 CSL syntax probe under the frozen
WSE-3 compile flags.

The compiler exited zero with complete bounded capture and produced 10 files
totalling 119,815 bytes. The process monitor completed 167 samples, observed
the required in-SIF `sdk_debug_shell compile` state, and reported zero
anomalies. Runtime, Fabric Simulator, and WSE launch counts were all zero.

This result is not a WaferQEq target-kernel compile, chemistry computation,
simulator execution, hardware execution, timing result, performance result,
cycle result, or scientific result. It does not authorize target compilation
or any runtime step. Every authority flag remains false.

`closure-inputs/` contains the immutable claim, receipt, receipt sidecar, and
the two verifier records consumed by the closure builder. `operator/` contains
the successful launcher and its console receipt. The preserved
`pre-source-launch-failure.log` records an earlier shell-quoting failure that
did not create the campaign claim and did not invoke the compiler.
The preflight directory retains the exact two-scan preapproval readiness record.

The complete run tree, generated compiler output, closure, launcher, and logs
are sealed outside normal Git in
`exp016-d0r3-compat-v1-run-001-full-evidence-seal-v2.tar.gz`, SHA-256
`e4514c3a8866f4f61b5a5feb4a2acc3adbb644ea8cc23fbb92d5b705c5cd1fc1`.
The immutable source tag is independently preserved in
`exp016-d0r3-compat-source-tag-seal-v2.bundle`, SHA-256
`4118772e1fb2205233d2c208db2f4c438ba0de8b533c292347aa7f00e6b474e4`.
Neither opaque artifact is committed on this branch.

The same-host verifier succeeded before closure publication. Publishing the
closure intentionally left the detached source checkout with that one
untracked file, so same-host verification is not replayed in place afterward.
The checkout is retired and must not be cleaned or reused.

The exact successful launcher command was:

```text
tmux new-session -d -s waferqeq-d0r3-run001-v2 /bin/bash /home/ubuntu/waferqeq-d0r3-run001-launch-v2.sh
```

See `CUSTODY.json` for exact source identities, artifact hashes, seal history,
and non-authority boundaries. `ARTIFACTS.sha256` covers every retained payload
committed by this evidence record.
