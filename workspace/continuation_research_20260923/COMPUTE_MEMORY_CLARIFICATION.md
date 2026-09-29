# Compute-PE memory versus SDK support-image maximum

Read-only extraction from preserved successful compiler receipts, 23Sep2026.
The reported `memory.json.max_low_memory_end` covers every stored ELF, including
SDK west/east I/O images. A repeated35,952-byte bound is dominated by a west
support image and must not be presented as the solver compute-PE footprint.

| Build | Compute images | Compute low-memory end, min–max bytes | All-image maximum |
|---|---:|---:|---:|
| CHO105 full projected ABI5 |35|26,400–27,696|35,952|
| CHO105 full residual-update ABI6 |35|25,872–27,120|35,952|
| CHO105 paired H/SUM component ABI7, compile-v3 |35|18,944–19,792|35,952|
|3000-row standalone scalar-H profile, compile-v3|1000|33,136–33,680|35,952|

Compute entries are the records whose file parent is exactly `bin`. This is
the same classification used by the retained ELF verifier. Values are ends of
allocated low-memory sections, including code/data/task-table; they are not
measured dynamic peak usage or a complete standalone SRAM model. High-address
special sections remain separately checked by the verifier.

Receipts are in `row_owned_1d_baseline_v1/cho105_full_v1/compile_tools/abi5`,
`compile_tools/abi6`, `paired_operator_v1/compile_control_v3`, and
`row_owned_1d_baseline_v1/naive_hp_subphase_compile_v3`, each under
`attempt-v1/retrieved/memory.json`. Original evidence is unchanged.

The paired component does not include the auxiliary solver. Its smaller static
footprint cannot establish full paired-solver fit or memory superiority.
