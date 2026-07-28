# Descriptor-driven 2D CSL candidate v1

This additive phase emits one deterministic SDK 2.10-facing source package for
each frozen synthetic host fixture:

- `line`: `3x1`, two causal stages, east/west traffic;
- `branch`: `2x2`, same-stage east and south sends from rank zero;
- `congested`: `3x1`, two same-stage receives at the middle PE with two packed
  logical values per transfer.

Every package is rebuilt from the already verified
`ProgramBindingV2` authority. It contains fixed-capacity, little-endian `u32`
program and arena upload images plus exact host-replay readback expectations.
The capacities remain fixture-specific because they are fields of the frozen
program headers; this phase does not rewrite or retag those authorities.

`verify_candidate_package` rebuilds the complete expected package independently,
rejects symlinks and any extra, missing, or changed byte, decodes every
unpadded program image, and re-runs the descriptor-v2 verifier and replay.

Emission is not compiler acceptance. It launches no compiler, Fabric Simulator,
or physical WSE, and it supports no cycle, throughput, scaling, or performance
claim.

From the repository root:

```text
python -m experiments.016_generic_csl_backend.descriptor_2d_v2.csl_candidate_v1 emit --kind line --output /tmp/waferqeq-line-candidate
python -m experiments.016_generic_csl_backend.descriptor_2d_v2.csl_candidate_v1 verify --kind line --package /tmp/waferqeq-line-candidate
```

The first compile spike must use the exact argument vector recorded in that
package's `compile-request.json`. Run it only in a fresh development-only
workspace under the existing compiler observation/audit controls. A successful
`cslc` exit still does not authorize simulator launch.
