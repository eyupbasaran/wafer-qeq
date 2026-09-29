# D0R4 v2 repaired WaferQEq target candidate

This directory is the prospective v2 recovery namespace for the repaired 3x1
WaferQEq target compile candidate. The 27 files under `package/` are
byte-identical, path for path, to the frozen v1 package. V2 changes only the
evidence-protocol integration that consumes the package.

The v1 authorized launch stopped at the preclaim readiness boundary because
the target runner compared the readiness producer's all-false authority map
with the target protocol authority map. No campaign or claim was created and
no version probe, compiler, runtime, simulator, or WSE process was launched.
V1 remains immutable and is not authorized for another invocation.

The package still represents two distinct `u32` words flowing from PE 0
resident storage through poisoned PE 1 transit storage, across an all-PE
barrier, and into poisoned PE 2 terminal storage. Its exact compile request is
unchanged:

```text
/home/ubuntu/software/cerebras/sdk/cs_sdk/cslc ./layout.csl --arch=wse3 --fabric-dims=10,3 --fabric-offsets=4,1 --params=width:3,height:1,REDUCE_COLOR_ID:8 --memcpy --channels=1 --width-west-buf=0 --width-east-buf=0 -o out --out-routes
```

The package manifest retains `launch_enabled: false`, and its compile request
retains `execution_authorized: false`. This directory grants no compiler,
runtime, simulator, physical WSE, chemistry, timing, performance, production,
or scientific authority. A future v2 compiler observation requires a frozen
v2 plan and tag, compiler-free qualification, disclosure, and fresh explicit
one-shot approval.

