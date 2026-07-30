# D0R2 generic SDK compatibility probe

This directory contains an independent 1x1 memcpy-enabled CSL program. Its
single question is whether the sealed SDK 2.10 WSE-3 compiler accepts a local
`u32` binding named `action_direction` and an assignment from that binding.
`layout.csl` and `pe_program.csl` are deliberately byte-identical to their D0R1
predecessors so D0R2 changes only the evidence protocol. Their D0R1 header
comments are therefore intentional controlled-variable evidence, not stale
namespace text.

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

Before any campaign or claim is created, the runner retains the shared lock and
performs the exact two-scan SDK readiness check. An unqualified readiness result
is advisory and non-consuming: it emits only the canonical readiness record and
creates no `run-001`, claim, receipt, or sidecar. Once readiness qualifies, the
runner creates the one-shot claim; every post-claim outcome consumes `run-001`
and retains a canonical terminal receipt plus SHA-256 sidecar under
`/home/ubuntu/wafer-qeq-evidence/exp016-d0r2-compat-v1/run-001`.

## Required annotated compatibility tag

Before `run-001`, the source checkout must be clean and detached at commit A,
with the sole annotated tag
`private-d0r2-exp016-compat-source-v1`.
The tagger identity must be `Eyüp Başaran <ebasaran21@ku.edu.tr>`.
Its message must be exact ASCII/LF:

```text
WaferQEq Experiment016 D0R2 generic compatibility source v1.

compat-source-commit: <commit-A>
compat-source-tree: <tree-A>
plan-sha256: <plan-SHA-256>
layout-sha256: <layout.csl-SHA-256>
pe-program-sha256: <pe_program.csl-SHA-256>
runner-sha256: <runner-SHA-256>
verifier-sha256: <verifier-SHA-256>
readiness-sha256: <readiness-module-SHA-256>
version-probe-sha256: 2068a42b0e15c1365925d93360646aa55d192db9e24af437105c4c6bd0d99cdd
```

The nine fields are ordered and closed: no missing, repeated, reordered, or
additional field is accepted. The runner reconstructs every value from the
detached checkout and records the realized tag object, peeled commit, and tree.
The plan fixes names and schema only, avoiding a commit/tag hash cycle.
