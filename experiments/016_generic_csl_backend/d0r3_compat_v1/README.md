# D0R3 v1 generic SDK compatibility probe

This directory is the prospective D0R3 v1 source namespace for the independent
1x1, memcpy-enabled SDK 2.10/WSE-3 syntax probe. Its `layout.csl` and
`pe_program.csl` files are byte-identical to the consumed D0R2 v2 controls. Their
D0R1 header comments are intentional controlled-variable evidence.

The only prospective compiler command is:

```text
/home/ubuntu/software/cerebras/sdk/cs_sdk/cslc ./layout.csl --arch=wse3 --fabric-dims=8,3 --fabric-offsets=4,1 -o out --memcpy --channels=1
```

The program is not a WaferQEq kernel. It has no runtime wrapper and does not
authorize a WaferQEq target compile, F0, chemistry, performance, runtime,
Fabric Simulator, or physical WSE claim.

The fixed prospective namespace is:

- checkout: `/home/ubuntu/wafer-qeq-d0r3-source-v1`;
- plan: `provenance/d0r3/exp016-d0r3-generic-compat-probe-plan-v1.json`;
- campaign: `/home/ubuntu/wafer-qeq-evidence/exp016-d0r3-compat-v1/run-001`;
- claim bytes: `waferqeq-exp016-d0r3-compat-v1-attempt run-001\n`;
- annotated tag: `private-d0r3-exp016-compat-source-v1`.

Before any claim, the runner must retain the shared lock, authenticate the
unchanged D0R2 readiness-v1 producer record, and establish that the entire D0R3
campaign is absent. A readiness-contract rejection is canonical,
non-consuming, and launches no child process.

## Required annotated compatibility tag

The source checkout must be clean and detached at the future source commit,
with the D0R3 v1 compatibility tag as its sole tag. No commit, tree, or tag-object
ID is predicted here. The tag message narrative and ordered fields are:

```text
WaferQEq Experiment016 D0R3 generic compatibility source v1.

compat-source-commit: <commit>
compat-source-tree: <tree>
plan-sha256: <plan-SHA-256>
layout-sha256: <layout.csl-SHA-256>
pe-program-sha256: <pe_program.csl-SHA-256>
runner-sha256: <runner-SHA-256>
verifier-sha256: <verifier-SHA-256>
readiness-sha256: <readiness-module-SHA-256>
closure-builder-sha256: <closure-builder-SHA-256>
closure-schema-sha256: <closure-schema-SHA-256>
version-probe-sha256: 2068a42b0e15c1365925d93360646aa55d192db9e24af437105c4c6bd0d99cdd
```

The plan binds names, schemas, policies, and ordered hash fields without
embedding future Git IDs or source-control hashes. The annotated tag binds the
realized commit, tree, plan, sources, runtime controls, and closure controls.
The later closure may bind the realized tag object and retained evidence,
which keeps the dependency graph acyclic.
