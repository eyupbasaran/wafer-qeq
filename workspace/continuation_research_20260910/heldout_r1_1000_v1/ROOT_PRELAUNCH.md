# Root R1_1000 launch review

10 September 2026. The predecessor pilot basic-viability gate passed. Its final
root audit result SHA-256 is
`7e350fc59b039e1cc6eeb2196df07a57a091ea870a08d5383f64675582d0cb91`.

Root reviewed the complete inherited pilot harness, all successor differences,
the prepared input,14 passing synthetic test groups and the sealed identities.
The added full mocked local-to-remote roundtrip covers exact POSIX local intent
and identical canonical LF protocol serialization, using pinned real input bytes
without running LAMMPS. No original physical setting or seed changed.

Prepared seal SHA-256:
`681a4ea08d8b565f9bf0daa88aef04bd4b810306524c4b2765cd5756e194ff6d`.

Payload SHA-256:
`3e9ea676e67284106e7bb3f513bd572908e8f419dd93b9d69c7d643b99a4509f`.

Remote script SHA-256:
`552776d9a5a253173313763df4f0083381fb8461325b3e319ad3d604777d667e`.

Launcher SHA-256:
`a9f4e2304f9eff13815db0994e31b9d39a818cbac8699277343428cd5bfae971`.

Launch exactly once in the fresh namespace specified by PLAN.md. One stock
source child,1000steps,600CPU/660wall seconds; one SSH process with total720s
transport budget. No retry, exporter, operator/reference computation, candidate
solver, compiler or simulator. Retain partial failures. Root must independently
audit the retrieved state before treating this first selected geometry as valid.
