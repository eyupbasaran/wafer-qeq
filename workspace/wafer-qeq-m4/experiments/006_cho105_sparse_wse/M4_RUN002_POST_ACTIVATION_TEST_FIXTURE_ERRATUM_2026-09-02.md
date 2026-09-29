# M4 run-002 post-activation test-fixture erratum (2026-09-02)

## Status and narrow purpose

This is a forward-only governance and test-fixture correction for M4 run-002.
It does not authorize execution. It repairs one deterministic preclaim blocker:
the frozen 26-module compiler-free suite runs after A2, but two historical tests
treated the current activation-repair receipt as if it would remain inactive.
After A2 legitimately changed that receipt to active, those tests would have
failed even though the scientific implementation and activation evidence were
correct.

## Historical fixture custody

Assertions about the inactive repair state now consume this immutable fixture:

`tests/fixtures/m4_run002_activation_repair_g13_63b7b66052e0_inactive_v1.json`

The fixture is byte-identical to the receipt blob stored at G13 commit
`63b7b66052e047fbe867e852560dc030b9d99f19`:

- Git blob OID: `a8b15ccbbdf506056cc1272c63871691b71b6053`
- bytes: `9511`
- SHA-256: `2c219412acb02d5e8e2bb155e773fd930ae828c6891427f06d4b2ad19f0045ec`
- historical status: `owner-review-pending-inactive`

This fixture is evidence of the historical G13 state only. It grants no
authority and must never be substituted for the current activation receipt in
the activation gate, wrapper, qualification builder, or campaign execution.

## Current activation authority remains separate

The sole current activation authority remains:

`provenance/protocol_freezes/m4_sparse_multicast_run002_activation_repair_v1.json`

The gate continues to read that live path as the current receipt and requires
its active owner-authorized semantics. The future A2 activation commit still
changes exactly that one file. The preceding Q7 qualification commit still
adds exactly one fresh preactivation qualification record. Neither the
historical fixture nor this erratum is changed by A2.

The new Q7 input ledger must bind the historical fixture and this erratum by
path, byte length, and SHA-256, independently from its pre-A2 snapshot of the
current receipt. The activation-gate result labels the current active receipt
and historical fixture separately.

## Regression contract

The nonrecursive regression
`tests/test_experiment006_m4_run002_post_activation_focused_suite.py` creates a
local temporary repository copy, records a baseline Git commit, applies a
canonical synthetic post-activation mutation to only the live receipt, and
requires `git diff --name-only` to contain exactly that receipt path. It then
invokes only the frozen 26 focused modules; the regression module is excluded
from that invocation. The terminal summary must report exactly `583 passed`.
The Git diff is checked again afterward.

Before recording the temporary baseline, the regression authenticates the
historical fixture and seeds only the temporary copy of the live receipt with
those bytes. This makes the regression repeatable both before and after the
real A2 commit; it never rewrites the production repository's live receipt.

The synthetic receipt is a fixture-isolation simulation, not campaign evidence
and not an activation artifact. The regression performs no network access,
SSH, Cerebras compilation, materialization, simulator/runtime launch, timing,
chemistry evaluation, or physical-WSE operation.

## Preserved scientific and execution semantics

This correction does not alter any CSL or Python scientific source, dataset,
graph construction, chemistry observable, threshold, acceptance rule, sample
size, arm order, process order, compile count, materialization count, timing
method, retained-run contract, or one-shot namespace. It adds no retry,
overwrite, outcome-access, simulator, timing, or physical WSE-3 authority.

G14 is therefore a governance/test-fixture repair only. Any later Q7 and A2
records remain separately authenticated forward commits and retain their
existing fail-closed boundaries.
