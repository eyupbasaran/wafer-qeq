# Selective-accumulation runtime transport

Source and synthetic tests only. This author did not prepare a real package,
connect to the VM, compile, run a solver or simulator, or recompute a reference.
Root owns all preparation, transport, execution, retrieval and acknowledgement.

## Required prospective evidence

Both actual policy compilations must have complete received receipts, unarmed
ACKs, independent 35-compute/315-matrix-object ELF audits and the common source
review. The frozen numerical auditor's root-authenticated prelaunch binding must
join both actual admissions before either runtime is prepared. The binding is
supplied with an explicit SHA; policy is an explicit integer and is never inferred
from returned output.

`check_pair` is a read-only gate. It verifies both admission/evidence trees before
the inherited preparation writes anything. Only the selected admission and its
closed nonnumeric evidence are packaged. The root binding is packaged as hash
metadata. The local numerical auditor, reference archive and host matrix are
excluded. Method inputs are the exact cold chi/B archive and frozen matrix arrays
required by the portable harness; the matrix remains compile-initialized.

## Root-only CLI

```
python -B adapter.py prepare --accumulation-policy 0 \
  --binding ROOT_BINDING --binding-sha256 ROOT_BINDING_SHA \
  --admission-0 ACTUAL_POLICY0_ADMISSION --admission-1 ACTUAL_POLICY1_ADMISSION \
  --compile-control SELECTED_COMPILE_DIRECTORY \
  --harness ../selective_portable_v1 \
  --fixture ../selective_accumulation_v1/candidate-allcomp-v1 \
  --output FRESH_LOCAL_DIRECTORY --runtime-seconds 3600 --version v1
```

Policy 1 uses its selected compile directory and `candidate-selective-v1` fixture.
Default host is the pinned `13.49.240.46`; changing it fails the prepared check.
Subsequent `launch`, `progress`, `collect`, `verify-ack` and `acknowledge` actions
take only `--output`. Namespaces are separated by `allcomp` / `selective` and the
fresh version. Each prepare/launch is explicit, exclusive and has no automatic
retry. Root must hold launch if any earlier operation has uncertain custody.

## Honest time reservation

Both local preparation/launch and remote initial admission require 4,800 seconds
remaining before the 28 September 21:00 UTC research deadline. The component sum:

| Component | Seconds |
| --- | ---: |
| Launch transport | 180 |
| Outer supervisor wait (contains 3,600 simulator / 3,780 runner bounds) | 3,840 |
| Two owned-group termination allowances | 42 |
| Guard completion | 30 |
| Publication, separately alarm-bounded | 180 |
| Complete retrieval | 240 |
| Receipt ACK | 120 |
| Safety margin | 168 |
| Total | 4,800 |

This is a conservative admission reservation, not an empirical runtime estimate.
Publication uses `min(180, remaining_absolute_deadline)` instead of consuming the
entire remaining window. Existing process-support, original boot/guard checks,
group identities, collection and ACK code remain inherited and pinned. If an
OS/transport failure leaves termination uncertain, no retry or custody success is
inferred from the time budget.

## Readback and acceptance

One cold driver session: one H2D, one entrypoint, 85 D2H operations, one stop;
ABI30, 35 PEs, all dynamic and initial/final static words, 400 H / 200 update caps.
The outer runner checks expected policy and lifecycle/custody only. Independent
local numerical/clock audit and actual outer-custody joins remain required.

No numerical requirement, timing bracket or reference changed here. A selective
result must be compared with both its ABI30 paired control and the strongest
accepted accurate control, including the ABI29 3,708,288-cycle result. A slower
selector-bearing control cannot be used to manufacture an improvement.

## Verification

First bounded local test operation: `test-capture-v1`, exit 0, known terminated,
0.659 seconds. All 12 test groups passed in `tests-v1/result.json`. Tests block
subprocess/socket/preparation calls, use fake ELF bytes/custody, preserve real
frozen method/source identities, and cover both policy payload joins, missing
second admission, binding/policy mutations, all35 arithmetic status proof,
reference exclusion, missing auxiliary image, false receipt, exact 85-read
portable/stdlib session equivalence, local collection module resolution,
deadline admission, publication cap and unchanged collector/ACK templates.
