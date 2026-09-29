# Checked scalar leaves: smaller code, still no linked fit

The first15September trial added noinline to pilot_add and pilot_mul while
retaining the measured inspect-only boundary. All bodies, matrix inputs,
diagnostics and communication remained unchanged. One compiler ran74.331s,
exit1 with PE-memory linking errors (.bss, task table, .data.hi). No timeout,
forced termination or remaining process-group descendants was observed.
The selected grid was never run.

All1053returned files verified under receipt
f0d6a0fb49aa615e45b4c81a5719291e27a4edd6da0b20b73ed6ddb8a632ff5f.
Transport115.5s is orchestration time, not a device-performance result.

| Owner | Raw allocated bytes | Saving vs original | Saving vs inspect-only |
| --- | ---: | ---: | ---: |
|0|52118|5700|1900|
|41|53854|5700|1900|
|519|54118|5708|1908|
|999|53506|6048|1952|

All savings are code. Data/BSS totals and named static allocation shapes are
unchanged, with exact raw matrix payloads authenticated. Allocation-shape
equality does not establish every initialized byte or dynamic runtime state.
Raw totals are not linked endpoints or exact overflow sizes.

The additional savings fall below the predeclared2048-byte threshold on every
owner. Retire this candidate as the next fit intervention; preserve it as a
measured engineering ablation. Do not accumulate its add/mul flags in the next
trial or lower the threshold retrospectively. No numerical result, full-grid
fit, speedup or paper-ready result was obtained.

The emitted add and multiply helpers occupy32B and24B. barrier_done still
occupies12632/12668/12708/13424B. The next different hypothesis is outlining
shared short-vector reduction helpers from the inspect-only baseline; this
requires source review and its own fresh trial. No such trial has launched.

The compiler stderr again ends with a linker-worker termination complaint;
the independent process-group record reports known termination and zero
remaining descendants. Global process checks remain part of the next guard
handoff. The latest job is awaiting_results until exact acknowledgement.
VM remains running; no shutdown requested by this trial.
