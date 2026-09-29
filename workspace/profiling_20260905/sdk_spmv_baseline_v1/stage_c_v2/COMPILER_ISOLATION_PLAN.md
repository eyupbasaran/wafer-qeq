# Compiler isolation after the v2 failure

Stop changing the SpMV algorithm until a small compiler-only test identifies the failing source layer. V2 removed all output-color warnings but still failed at the same generic MLIR assertion. This rules out “the warnings disappeared, therefore compilation is fixed”; it does not identify a replacement root cause.

## What the evidence establishes

The preserved `evidence-v1/logs/compile-candidate.json` records exit 250 from the single WSE3 compiler command. The log ends in `mlir::Attribute::cast<StringAttr>` asserting `isa<U>()`, and its SHA-256 is `ac46be1f63970a3169a5ac5c023fbd7f4ddab6c0fb05660d10464ee55cefe5c5`. Unlike v1, it contains no `fabric_color` warnings. The worker then stopped; there is no numerical result or runtime qualification. The assertion gives no source location or compiler pass. Similar terminal text in two builds does not prove the same triggering source construct.

This is a compiler internal failure. It could be triggered by legal code, incomplete source configuration, a compiler regression, or an unsupported combination. No public release-note match for this particular `StringAttr` assertion was found in the bounded review. That is not an exhaustive issue search or proof that the issue is unknown to Cerebras.

## Source/API triage

The surviving routing configuration is not obviously contrary to the published API. `@set_local_color_config` is allowed in PE top-level comptime blocks. Its `routes` and `switches` fields, `pos1.tx`, `pos2.rx`, `pos3.invalid=true`, `ring_mode=false`, `current_switch_pos=0` and `pop_on_advance` are documented. WSE3 supports switches on colors 1 and 2, the two vertical-train colors here. This evidence supports isolating the route configuration, not deleting or rewriting it. See the official [routing/switching builtin reference](https://sdk.cerebras.ai/csl/language/builtins#set-color-config-set-local-color-config).

The manually constructed control-wavelet words are computed from public integer constants before runtime. Their eventual routing behavior has not been tested on the device. They are worth retaining in the static compiler probe because their compile-time constructor can be separated from sending them. A compile-only pass cannot validate their runtime switch-reset semantics.

Allreduce removal has no observed dangling import/parameter/export: the v1 and v2 host source checks bound both kernel and layout changes. Reintroducing synchronization would confound isolation and restore resource conflicts; it is not a justified fix. The typed nested `Params` record carries colors, task IDs and booleans from the unchanged SDK layout helper. The [SDK 2.10 release notes](https://sdk.cerebras.ai/sdk-release-notes/sdk-rel-notes-cumulative#version-2-10-0) document named-struct/coercion changes, but provide no evidence that this record is the assertion's cause. Include this parameter path unchanged in the static probe.

`--out-routes` is a documented diagnostic flag, and prior preserved project compiler commands also use it. A source-dependent route-printing problem remains possible; there is no evidence of a universally invalid flag. The official [compiler reference](https://sdk.cerebras.ai/csl/csl-compiler#out-routes) supplies its intended behavior.

## A bounded compiler-only isolation sequence

Prepare all probe sources and argument vectors locally first. Use one authenticated SDK image/launcher, one fresh output directory per probe, no automatic retry, no `cs_python`, no `SdkRuntime`, no simulator, and no hardware endpoint. Each source below is public SDK code or a synthetic compile-only derivative. Do not include the QEq fixture, matrix, trajectory, host traces or numerical captures. The maximum is five distinct compiler invocations, with the stop decisions below; these are different tests, not retries of a failed campaign.

| Probe | Source and single question | Interpretation / stop rule |
|---|---|---|
| A | Exact public `topic-15-wse3-microthreads` layout plus its two PEs, using its stock WSE3 compile arguments. Does a supported minimal SDK example compile in this image? | If it fails with the assertion, stop source-port work and retain this small public reproducer. Investigate image/launcher/compiler with Cerebras. |
| B | Exact A source and arguments, adding only `--out-routes`. Does that diagnostic option change the result? | If A passes and B fails, stop and report a diagnostic-path reproducer. Do not claim the SpMV source is fixed. |
| C | Synthetic 3×4 static scaffold: exact SDK typed `get_params`/parity/boundary logic, v2 fixed queue initialization, six routing colors, the two switch configurations, and control-word constructors. Bind no-op task bodies and a no-op exported RPC; no asynchronous DSD operation or SpMV arithmetic. | If A/B pass and C fails, the failure is reproducible in the static parameter/configuration layer. Stop with this scaffold; inspect parameter, route and switch subsets locally before another separately specified compiler test. |
| D | Exact C plus a tiny exported function using a fixed one-element memory buffer and the same explicit `@load_to_dsr` / async `.activate` / `.ut_id` pattern as a west send. Keep all C static configuration. | If C passes and D fails, the added explicit-DSR lowering path is implicated. This does not establish a numerical or scheduling error. Stop with the small pair. |
| E | Full generic v2 SDK-derived source, compiled at synthetic N=12 on 3×4 PEs with small legal capacities; no matrix values or host payload. Use the same harmless diagnostic policy as the passing preceding probes. | If C/D pass and E fails, static setup alone is insufficient to trigger the issue; the full PE function graph or its interaction with configuration is implicated. If E passes, the remaining difference includes the original geometry/capacities and full-size compilation. Stop and report that boundary; do not launch the original runtime. |

For A, use the compile line in the official [topic-15 command script](https://github.com/Cerebras/sdk-examples/blob/4866cf330333446cb5e529e10f36be4600d1df29/tutorials/topic-15-wse3-microthreads/commands_wse3.sh), omitting its subsequent runtime command:

```text
cslc --arch=wse3 ./layout.csl --fabric-dims=11,3 --fabric-offsets=4,1
  -o <fresh-A-output> --memcpy --channels 1
```

The [layout](https://github.com/Cerebras/sdk-examples/blob/4866cf330333446cb5e529e10f36be4600d1df29/tutorials/topic-15-wse3-microthreads/layout.csl) and [sender](https://github.com/Cerebras/sdk-examples/blob/4866cf330333446cb5e529e10f36be4600d1df29/tutorials/topic-15-wse3-microthreads/left_pe.csl) are already available as exact local Git objects. Do not run `commands_wse3.sh` wholesale because it invokes `cs_python`. Keep the retrieved source commit in the probe manifest; it is supporting public test material, not a change to the benchmark's pinned branch.

For C–E, 3 columns × 4 rows covers even/odd columns, first/last columns, and first/interior/last rows while satisfying the SDK layout's `prows >= 4`. A candidate tiny parameter set for E is `nrows=12,ncols=12,pcols=3,prows=4,max_local_nnz=1,max_local_nnz_cols=1,max_local_nnz_rows=1,local_vec_sz=1,local_out_vec_sz=1,y_pad_start_row_idx=3`, fabric 10×6 at offset (4,1), one memcpy channel and zero extra buffers. Review these synthetic compile parameters against source array bounds before execution; they do not describe a scientific test matrix. Queue colors and global comptime configuration must actually remain in C's emitted artifacts; an optimized-away no-op is not evidence that the static layer compiled.

The tiny explicit-DSR pattern in D should follow the [documented WSE3 microthread/DSR syntax](https://sdk.cerebras.ai/csl/language/microthreads_wse3#usage-and-semantics). It exists only to make the relevant operation reachable by the compiler. The RPC is never invoked.

## Evidence and follow-up boundaries

For each executed probe retain source bytes/hashes, full argv, SDK image/launcher hashes, exit status, stdout/stderr, and all produced compiler artifacts in its own namespace. Report ordinary compile diagnostics separately from the exact internal assertion signature. Successful compilation establishes no runtime correctness, performance or chemical validity.

The first failing small pair is the handoff target. A useful Cerebras report can contain only the public/synthetic source, compiler version/image identity, exact compile argv and diagnostic text. Inspect logs for local identifiers before sharing; this plan authorizes no external submission. If none of these five tests isolates the original failure, return the bounded findings and decide the next diagnostic explicitly. Do not use absence of a root cause to justify another algorithm rewrite or a solver run.

This review is read-only apart from this new plan file. It changes no v2 source, package or evidence and performs no compiler, network-to-VM or runtime operation.
