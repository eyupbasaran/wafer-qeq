# SDK tool investigation: raw-object source attribution is still unresolved

The investigation found the target-specific tools, but has not produced a
source-line/code-byte attribution. No new compile, simulator run, solver result,
memory-fit result or speedup was obtained. All earlier sources and evidence were
preserved. This note supplements the earlier OUTCOME.md; it does not replace it.

## Observed results

| Diagnostic | Result |
| --- | --- |
| SDK LLVM utility help | llvm-readelf exists and targets cs-cerebras-csos; its help exposes no DWARF line decoder. llvm-objdump and llvm-dwarfdump are absent from the inspected bin directory. |
| SDK cs_readelf help | Provides target-aware ELF, memory, symbols and fabric metadata. No source-line decoding option appears in its help. |
| SDK Python ELF reader | pyelftools 0.31 rejects the preserved outlined owner-519 ET_REL object with `ELFRelocationError('Unsupported relocation type: 6')`, using relocations enabled and external links disabled. |
| Target utility inventory/help | The exact LLVM bin contains elf2am, elf2jsondebug, elf2lst, llvm-readelf and llvm-readobj. Help for elf2jsondebug and elf2lst was captured successfully. |
| One offline elf2jsondebug operation | Exit 1: `elf2jsondebug: error: expected executable ELF`. It created an empty diagnostic JSON file. No source information was decoded. |

The last result is an input-format limitation, not another compiler failure.
The retained pilot inputs are relocatable objects (ET_REL). The unsuccessful
pilot link produced no selected full-kernel executable ELF; the nineteen linked
files from that attempt were stubs. Substituting a stub would not measure the
pilot callback. No ELF-header coercion, relocation skipping, relinking or new
compiled-tree materialization was attempted.

The help for elf2lst is preserved, but it was not run on an object. Its ET_REL
support remains unknown. These checks do not establish that every SDK facility
is unable to inspect relocatable debug information.

## Scope and custody

Five distinct diagnostic operations each used one SSH connection with
ConnectionAttempts=1. They were separate inventory, help and offline-decoding
operations, with no automatic or within-operation retry. Their transport
durations were 4.625, 4.469, 4.563, 5.000 and 4.953 seconds. These are diagnostic
wall times, not scientific performance measurements.

Each container helper terminated with no live process-group members. There
were no timeouts or forced termination signals. The last helper returned exit
2 to report its child decoder's exit 1; the failure output was retrieved.
The decoder itself took 0.520 seconds. No compiler, SdkRuntime, simulator or
scientific computation was invoked.

The held guard job remained `resident-outline-reduce-compile-v1-20260914`,
awaiting_results. Each operation verified unchanged guard state and rehashed
the prior receipt, four retained objects, the capture manifest, kernel source,
generation manifest and compile status. Object-inspection containers bound
the preserved namespace read-only. Only fresh diagnostic namespaces were used
for new scratch/metadata. No receipt was acknowledged, no cleanup was performed
and no shutdown was requested. The VM was left running.

Thirteen local regression tests passed. Separate prelaunch assertions checked
the target-tool allowlists, single decoder command, read-only input bind and
output-file/core limits. The first help query's successful record is preserved
unchanged. Two supervision improvements were applied only in subsequent new
scripts: protecting selector setup after process creation, and terminating
promptly when output reaches its bound.

## Exact evidence

All paths below are relative to this directory.

| Evidence | SHA-256 |
| --- | --- |
| sdk-tools-v1/result.json | ff59977d0884368153edc0a1d14f0ee02b639565d128e3461adf110da76dda39 |
| cs-readelf-help-v1/result.json | 1993adbfbc0b9495327a36f8d841a1db89a3c8009aecc415caadacd02d0375d2 |
| sdk-dwarf-probe-v1/result.json | dd77e3c73e8b5aaa36594f7a7d3ac0def8feb38851714fd8741286c7222df266 |
| target-tools-help-v1/sdk-tools-v1/result.json | be8ed1c349c521148608ebafd80ade14b34160fbc0c1fdf8e6587dea038aaf89 |
| target-debug-json-v1/result.json | 90b88c8b60ea804801bef2534977a610e68d865eaa31d186e7d76e3f40dccea4 |
| target-debug-json-v1/decode-result.json | 307ee101017f7e726c6000f26194026844ad30390e724a8a1c1d82484c0336e9 |

Target decoder identity: elf2jsondebug, 150,504 bytes, SHA-256
`9d29fe4fcfc7761ed7f0a56d7ed75374f3f4e0cfe7bbc597f4625d8ecadf10ac`.
The exact input was outlined owner 519, 296,328 bytes, SHA-256
`bdadb15733c04af1ab5a41c526d5018ab9f28be6a5b35d1cb61423f07234acc9`.

The official [SDK installation guide](https://sdk.cerebras.ai/installation-guide)
identifies cs_readelf as the SDK's ELF inspection wrapper. The
[GUI documentation](https://sdk.cerebras.ai/debug/sdk-gui) describes source
navigation from instruction traces; it does not establish an offline ET_REL
decoding path. No GUI, debug session or new trace was launched.

## What can support the next experiment

Independent local checks of the frozen original pilot_math.csl and prior pilot
owner-519 object found:

| Helper | Direct textual source callsites | Emitted .text STT_FUNC symbols |
| --- | ---: | ---: |
| pilot_add | 7 | 0 |
| pilot_mul | 8 | 0 |
| pilot_regular | 8 | 0 |
| pilot_inspect | 9 | 0 |

There is no helper named pilot_finite. Counts exclude function definitions and
are not dynamic execution counts or counts of inlined machine-code copies.
These facts make isolated outlining of an arithmetic/checking helper a testable
hypothesis. They do not establish its saving or show that it will make the
program fit. The ineffective pilot_reduce ablation must not be accumulated as
an accepted optimization.

Before another compile: select one minimal source change against the original
pilot, preserve arithmetic order, FP32 semantics, diagnostics and collective
ordering, and assess call-stack/DSR lifetime risks. Decide in advance which raw
symbol/section change would support the hypothesis, then require linked fit and
numerical/runtime validation separately. The completed compile authorization is
consumed; this diagnostic does not authorize another compile or runtime.
