# D0R1 generic SDK compatibility probe

This directory contains an original, independent 1x1 memcpy-enabled CSL
program. Its single question is whether the sealed SDK 2.10 WSE-3 compiler
accepts a local `u32` binding named `action_direction` and an assignment from
that binding.

The prospectively fixed compile-only command is:

```text
/home/ubuntu/software/cerebras/sdk/cs_sdk/cslc ./layout.csl --arch=wse3 --fabric-dims=8,3 --fabric-offsets=4,1 -o out --memcpy --channels=1
```

The probe has no runtime wrapper and must never launch Fabric Simulator or a
physical WSE. It is intentionally separate from the WaferQEq target source:
it neither imports nor copies that kernel, and it makes no claim about whether
the target compiles.

A clean compiler success establishes only syntax compatibility for this tiny
program under the exact recorded toolchain. A compiler rejection, timeout,
capture failure, identity change, output-tree race, or exclusivity anomaly
does not establish compatibility. Neither outcome authorizes a target compile,
F0, chemistry or scientific claims, performance claims, runtime execution,
simulation, or WSE execution.

The one-shot runner consumes `run-001` on every outcome and retains a canonical
terminal receipt plus SHA-256 sidecar under
`/home/ubuntu/wafer-qeq-evidence/exp016-d0r1-compat-v1/run-001`.

## Required annotated compatibility tag

Before `run-001`, the source checkout must be clean and detached at commit A,
with the sole annotated tag
`private-d0r1-exp016-compat-source-v1`.
The tagger identity must be `Eyüp Başaran <ebasaran21@ku.edu.tr>`.
Its message must be exact ASCII/LF:

```text
WaferQEq Experiment016 D0R1 generic compatibility source v1.

compat-source-commit: <commit-A>
compat-source-tree: <tree-A>
plan-sha256: <plan-SHA-256>
layout-sha256: <layout.csl-SHA-256>
pe-program-sha256: <pe_program.csl-SHA-256>
runner-sha256: <runner-SHA-256>
verifier-sha256: <verifier-SHA-256>
version-probe-sha256: 2068a42b0e15c1365925d93360646aa55d192db9e24af437105c4c6bd0d99cdd
```

The eight fields are ordered and closed: no missing, repeated, reordered, or
additional field is accepted. The runner reconstructs every value from the
detached checkout and records the realized tag object, peeled commit, and tree.
The plan fixes names and schema only, avoiding a commit/tag hash cycle.
