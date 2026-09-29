# Runtime admission for trusted compiler controllers v1 and v2

This fresh adapter differs from v1 only in local compile-receipt verification:
it selects the matching reviewed compiler controller by its exact byte length
and SHA-256 in the actual compile preparation. Unknown or modified controllers
are rejected before importing them. Selection records the admitted controller
in the new runtime preparation.

The v1 and v2 compiler controllers remain separate. The runtime transport still
uses the v1 bootstrap template. `remote_runtime.py` and `provenance.py` are
byte-identical to runtime-tools v1. Generated runtime bootstrap, collector and
ACK code are identical. The 5400/5580/5640-second runtime bounds and 180-second
publication margin are unchanged for both arms.

All 14 offline tests passed (`tests-v1`, process wall 0.162720 seconds), including
unknown-controller rejection, exact installed trusted hashes, and unchanged
remote semantics. No SSH or scientific execution occurred.

Adapter SHA-256:
`8de3276a22b9ccb0e294b92c626b00e0784b4ae1fab580c25c26a35ff464fb8b`.

The original `dense_runtime_v1` package remains preserved and superseded. New
natural-arithmetic dense/sparse runtime packages must use fresh output paths,
fresh namespace versions and their actual successful compile/ELF proof/ACK
admissions. The admission assembler remains controller-agnostic and preserves
the exact evidence. Do not launch a runtime from partial or timed-out builds.
