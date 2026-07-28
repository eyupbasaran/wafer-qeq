# Descriptor-driven 2D v2 host bridge

This additive Experiment 016 slice converts an already verified
`ScheduleIR + AbstractProfile + DeviceSchedule + DeviceExecutionContract` into
an explicit, content-addressed `ProgramBindingV2` around the existing host
`abi.DeviceProgram`.

It is deliberately host-only. It emits no CSL, invokes no compiler, launches no
Fabric Simulator job, runs no WSE hardware, and authorizes no performance claim.

## Coordinate and identity rules

- Rank order is row-major: `rank = y * width + x`.
- Positive logical and fabric `y` is **SOUTH**.
- A send toward `(x, y + 1)` is `SOUTH`; the matching receive is `NORTH`.
- Operation token `0` is reserved. Device operation `abstract_batch_index = i`
  maps exactly to operation token `i + 1`.
- Logical value token `0` is reserved. Logical `value_id = v` maps exactly to
  value token `v + 1`.
- Resident, transit, and terminal region tokens are logical-value identities.
- Send/receive buffer region tokens are operation identities. This is necessary
  because one packed action can contain multiple logical values; each lane still
  retains its exact logical-value token.

The frozen v1 Experiment 016 checker uses the opposite vertical direction names
and assumes one value token per packed buffer. The v2 verifier therefore checks
the original program independently, then invokes that checker only on an
internal N/S-swapped, token-normalized structural shadow. The shadow is never
returned or emitted and cannot establish v2 token or direction semantics.

## What is independently checked

`verify_descriptor_program_v2` re-runs the existing DeviceSchedule and
DeviceExecutionContract verifiers, recomputes every authority digest, checks the
program content address and header tag, reconstructs every storage region,
stage, action, lane, endpoint, direction, operation token, logical value token,
descriptor record binding, poison word, and capacity from the input IR, and
performs deterministic stage/barrier replay. It also compares final replay
arenas with the frozen structural replay and verifies every remote terminal
against its source words.

## Synthetic conformance fixtures

- `line`: exact `3x1` causal forwarding path, `0 -> 1 -> 2`.
- `branch`: exact `2x2` same-stage branch, `0 -> 1` east and `0 -> 2` south.
- `congested`: exact `3x1` two-sided same-stage receive at PE 1, with two packed
  logical values in each direction.

These are synthetic host conformance fixtures, not compiled or simulated
experiments.

Run the focused checks from the repository root:

```text
python -m pytest -q tests/test_experiment016_descriptor_2d_v2.py
python -m ruff check experiments/016_generic_csl_backend/descriptor_2d_v2 tests/test_experiment016_descriptor_2d_v2.py
python -m ruff format --check experiments/016_generic_csl_backend/descriptor_2d_v2 tests/test_experiment016_descriptor_2d_v2.py
```
