# M4 run-002 activation-receipt provenance erratum (2026-08-19)

## Status and scope

This append-only erratum corrects a provenance-state mistake discovered after
the Amendment 3 receipt was activated. Five compiler-free tests continued to
open the live Amendment 3 receipt while asserting facts that belonged to its
historical inactive form. Once the live path changed from the qualified
inactive bytes to the owner-authorized active bytes, those tests became
deterministically incompatible with the authorized state.

This erratum does not alter the M4 scientific source, dataset, P/S arms,
process order, endpoints, correctness checks, thresholds, runner behavior,
compile command, retained-timing protocol, or physical-WSE prohibition. It
does not authorize execution. Authority can arise only from the separate
run-002 activation-repair receipt after a fresh compiler-free qualification
and a one-file activation commit.

## Preserved predecessor states

The following objects are immutable predecessors and remain independently
meaningful:

- G10 governance commit
  `9c9208687b6f377d855f7837e2ad085b07461769` contains the canonical inactive
  Amendment 3 receipt at
  `provenance/protocol_freezes/m4_sparse_multicast_amendment_3_freeze_v1.json`.
  Its Git blob is `53fbf5b72ed2a59c083010937c8f1f99844d4b5b`, its byte length is 5,986,
  and its SHA-256 is
  `e01a2e59b828294a5ffd72eef956bc2831d8a171a347775df48e358f7c27eb08`.
- Q6 qualification commit
  `94c00328a26a76a4ec13343b7e7492a39ca18208` preserves the same path and
  exact Git blob. Q6 also adds only
  `provenance/qualifications/m4_sparse_multicast_run002_preactivation_v6.json`,
  29,374 bytes with SHA-256
  `9816e7c4901a176e05d6ea680e4728f02c31f0136a7fedd58135c7f734b51212`.
- Activation commit
  `128bb33412f4cc786632f992ce5e0edcda8d742d` changes only the Amendment 3
  receipt to the 5,329-byte active form with SHA-256
  `6df08c80c370e9320520ad2fa257e1c1862c4da4a068501788e12c81d60d9e2e`.
  Those live bytes remain preserved and are a predecessor authorization, not
  the authority for the repaired wrapper.

The new activation-repair receipt embeds the parsed canonical G10 inactive
record together with its exact commit, Q6 commit, blob, path, byte length, and
SHA-256. The embedded object is a semantic snapshot for compiler-free tests;
it is not a substitute for Git-object custody. The wrapper independently
authenticates the raw G10 and Q6 objects before any claim can be created.

## Forward-only repair topology

The repair is forward-only:

1. G11 adds this erratum, the inactive activation-repair receipt, and the
   exact gate, wrapper, and regression repairs.
2. Q7 adds one fresh compiler-free preactivation qualification bound to G11.
3. A2 changes only the activation-repair receipt from inactive to active,
   binding G11, Q7, and the exact Q7 qualification bytes.

At A2 the activation-repair receipt is the sole current authority. It
explicitly supersedes the earlier Amendment 3 activation receipt for the
repaired wrapper while preserving that receipt as an authenticated
predecessor. An inactive repair receipt grants no compile, materialization,
simulator/runtime, timing, outcome-access, retry, overwrite, scope expansion,
or physical-WSE authority.

## Pre-claim compiler-free gate

The complete focused compiler-free suite runs before the irreversible
machine-global claim. Its exact module and pass count are frozen by Q7. The
run must disable pytest cache and bytecode, return exit status zero, and end
with the exact all-passed count. It emits no persistent run-002 result or
JUnit file. Git custody and the activation gate are rechecked after the suite;
the live-process census and the claim/results namespace absence checks occur
immediately before atomic claim creation. There is no duplicate deterministic
pytest suite after the claim. Q7 remains the durable compiler-free JUnit
evidence.

This ordering prevents a deterministic governance-test mismatch from
consuming the one-shot claim. It does not make any future or global
non-execution claim and does not weaken the one-shot failure policy.
