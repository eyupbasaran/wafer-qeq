# Experiment016 development compile receipt

Status: **development-only; compiler-untrusted; execution-ineligible**.

`compile_development.py` receipt v3 performs the bounded source-only compiler
attempt for the frozen three-PE causal-line candidate. The wrapper itself does
not import the Cerebras runtime, launch Fabric Simulator, contact a WSE system,
or authorize either action. The selected `cslc` and dedicated version-probe
launcher are arbitrary code executed without an OS sandbox: either may spawn
descendants or contact networks. Removing known endpoint variables is privacy
hardening, not network containment.

Before invoking either executable, the wrapper:

1. verifies every frozen Experiment016 package-construction source and the
   exact vendored all-reduce inputs against checked-in SHA-256 values;
2. creates a fresh run directory directly inside a caller-selected,
   non-symlink workspace;
3. emits the source package into `source-package/`;
4. verifies the complete package inventory, manifest, compile request,
   line-image identity, and device-program identity; and
5. resolves `cslc` and a caller-supplied version-probe launcher to distinct
   regular executables and records stable device/inode/size/mtime/SHA-256
   snapshots for both before the probe, after the probe, and after compilation.

It invokes exactly two commands, without a shell:

```text
cslc-version-probe --version
```

The first line is the logical host argv retained in the receipt; its actual
executable is the absolute `--cslc-version-probe` path. That dedicated helper
must enter the pinned SDK 2.10 SIF and execute exactly
`/cb/toolchains/cslang/rel-sdk-2.10.0/202604012315-1813-1394a6ea/bin/cslc-driver
--version`. The host `cslc --version` interface is invalid because the SDK 2.10
wrapper parses `--version` as a missing source filename.

and, from the emitted `source-package/` directory:

```text
cslc ./layout.csl --arch=wse3 --fabric-dims=10,3 \
  --fabric-offsets=4,1 \
  --params=width:3,height:1,REDUCE_COLOR_ID:8 \
  --memcpy --channels=1 --width-west-buf=0 --width-east-buf=0 \
  -o out --out-routes
```

Example:

```text
python -m experiments.016_generic_csl_backend.compile_development \
  --workspace /home/ubuntu/wafer-qeq-development \
  --run-name exp016-line-001 \
  --cslc /absolute/path/to/cslc \
  --cslc-version-probe /absolute/path/to/cslc-version-probe \
  --timeout-seconds 60
```

The workspace must already exist and `exp016-line-001` must not exist. An
explicit `--cslc` value must be an absolute path; `--cslc-version-probe` is
required and must also be absolute. The defaults cap each captured compiler
stream at 4 MiB, compiled-tree inventory at 100,000 entries and 2 GiB, and
compilation at 60 seconds.

Both invocations receive an explicit copy of the host environment with
`CS_IP_ADDR` and `CMADDR` removed. The receipt records only whether each key
was present in the parent and the SHA-256 of its value; it never records the
raw endpoint value as environment metadata.

The wrapper retains
`development-compile-receipt.json` for successful and failed compiler
attempts. It records:

- separate resolved compile-launcher and version-probe paths, plus stable
  identity snapshots for both before the probe, after the probe, and after
  compilation;
- the logical host probe argv, exact in-SIF `cslc-driver` target path and argv,
  and exact bounded version result (`CSL version 2.10 (Cerebras SDK)` plus LF
  on stdout and empty stderr);
- exact argv, working directory, timestamps, duration, exit status,
  output-limit/timeout state, capture completeness, and process-group
  termination attempt/result;
- stdout and stderr bytes as Base64 with byte counts and SHA-256 values;
- selected environment paths and the Python import path;
- the frozen source and source-package closure;
- every regular file under `source-package/out/`, including route outputs,
  with size and SHA-256; and
- deterministic tree hashes and post-compile source/compiler integrity
  checks.

Receipt JSON is canonical ASCII JSON with sorted keys, minimal separators,
and one trailing newline. Output existence never implies compiler success:
the wrapper requires exit status zero, unchanged compile-launcher,
version-probe, source, and package bytes, a safe nonempty output tree, and no
timeout or output overflow.
Symlinks, reparse points, non-regular entries, path escapes, stale source,
mutated packages, and unbounded trees fail closed. Tree entry limits count
both directories and files before processing entries. File size is rejected
from `lstat` before opening when it exceeds the remaining byte budget; hashing
then reads no more than that budget and requires stable identity, size, and
mtime after the read.

On POSIX, each invocation starts a new session and timeout/overflow cleanup
signals the process group even when its leader has already exited. Parent and
stream readers share one monotonic deadline, followed only by a bounded
termination grace. Live-reader pipes are not synchronously closed. On Windows,
the wrapper starts a new process group but does not use a Windows Job Object;
descendants may therefore survive a terminated or already-exited leader. An
uncontained infinite descendant can retain daemon reader threads and pipes
after the wrapper returns: deadline and output-memory bounds are observed, but
thread/pipe lifetime is not bounded. The receipt reports this residual rather
than claiming containment. A qualifying compile attempt must run on
Ubuntu/POSIX under external containment.

Every receipt permanently contains:

```text
classification = development-only-compiler-untrusted
compiler_trusted = false
independently_audited = false
execution_eligible = false
simulator_launch_authorized = false
wse_launch_authorized = false
```

Even `compile-succeeded-development-only` means only that this exact compiler
process returned zero and produced a hashable output tree. It does not
authenticate compiler facts, establish image legality, authorize the disabled
`run_line.launch_line` wrapper, or provide Fabric Simulator or physical WSE-3
evidence. It also does not establish that arbitrary compiler code was
sandboxed. A separate independently trusted compile-tree/fact auditor remains
mandatory before any runtime work.
