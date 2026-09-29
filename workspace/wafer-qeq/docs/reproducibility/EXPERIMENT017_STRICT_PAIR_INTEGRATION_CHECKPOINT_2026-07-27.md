# Experiment017 strict-pair integration checkpoint

Date: 2026-07-27  
Status: development-verified; prefreeze; no simulator or device outcome

## Decision

The scientific primary for Experiment017 is now the 3-by-3
distinct-source/common-consumer packing-capacity strict pair. The historical
same-source 3-by-2 fixture remains development-only and evidence-ineligible.
The 4-by-5 artifact is retained only as a structural source control; it does
not establish an essential pair, A2-over-A1 advantage, production-generator
presence, or simulator eligibility.

No Fabric Simulator result, protected chemistry outcome, physical WSE-3
result, or end-to-end QEq performance result was opened or created in this
integration pass.

## Exact primary construction

Use row-major `rank=3*y+x` on a 3-by-3 mesh:

```text
consumer t = (0,0) = PE0
source s0 = (1,1) = PE4
source s1 = (2,1) = PE5

I0 / pruned-yx: 4 -> 1 -> 0
A0 / pruned-xy: 4 -> 3 -> 0
I1 / pruned-yx: 5 -> 2 -> 1 -> 0
A1 / pruned-xy: 5 -> 4 -> 3 -> 0
```

The current production development portfolio emits exactly one nonidentity
candidate for each role, and both are the registered `pruned-xy`
alternatives. The directed cross-role overlap signature in state order
`II,AI,IA,AA` is `1,0,0,2`. The designated alternative-path role load is
`0,1,1,2`. Role depths are two and three, so there is no role-swap grid
automorphism.

For positive integer payload `p`, objective order is:

```text
(occupied_epochs,
 launched_batches,
 maximum_directed_link_batches,
 payload_word_hops,
 transit_resident_words)
```

The exact regression expectations are:

```text
capacity 2p:
  II = (3,4,1,5p,3p)
  AI = (3,5,1,5p,3p)
  IA = (3,5,1,5p,3p)
  AA = (3,3,1,5p,3p)

capacity p:
  II = (3,5,2,5p,3p)
  AI = (3,5,1,5p,3p)
  IA = (3,5,1,5p,3p)
  AA = (3,5,2,5p,3p)
```

Therefore:

```text
O_2p(AA) < O_2p(II) < O_2p(AI) = O_2p(IA)
```

At capacity `2p`, A1 remains at `II`; A2 accepts exactly one joint
`pruned-xy,pruned-xy` move and reaches `AA`. At capacity `p`, both widths
finish at byte-identical canonical `IA`, and the A2 pair advantage
disappears. The regression independently verifies payloads `p=1` and `p=2`.

These are exact bounded abstract scheduler/optimizer facts. They do not imply
that the effect changes Fabric Simulator cycles.

## Control boundary

The canonical 4-by-5 structural-control record now fail-closes on:

```text
essential_pair_claimed = false
a2_over_a1_advantage_claimed = false
optimizer_critical_pair_status = unresolved
current_production_generator_presence_claimed = false
simulator_or_device_used = false
evidence_eligible = false
```

No exact same-parent overlap-broken sham exists for the 3-by-3 construction
under the current shortest-path and production-portfolio constraints. Before
a simulator sham-null claim is made, an executable matched control and
endpoint-native equivalence margin must be frozen prospectively. The current
4-by-5 artifact cannot fill that role.

## Pre-outcome simulator contract

The packing-specific protocol corrects the old generic epoch-sign mismatch:

- exact epoch ties are `non-informative`, never concordant or discordant;
- a homologous activity endpoint must be chosen before any outcome is visible
  from routed-batch events, packets, flits, or directed-link activity;
- cycles are forbidden as a substitute for that mechanism endpoint;
- with `Delta_M(C)=M(A2,C)-M(A1,C)`, the mechanism alternative is
  `Delta_M(2p)-Delta_M(p)<0`;
- with `Delta_C(C)=cycles(A2,C)-cycles(A1,C)`, the separate performance
  alternative is `Delta_C(2p)-Delta_C(p)<0`;
- a cycle tie preserves only lower claim levels, and a cycle regression
  rejects the performance claim;
- the capacity-`p` A1 and A2 route bytes must both be canonical `IA`; and
- simulator work requires an exclusive lock, fixed engine/environment,
  cold resets, and no concurrent simulator experiment.

Claims remain separated into abstract theorem, implementation, simulator
mechanism, simulator performance, chemistry/end-to-end QEq, and physical
WSE-3 levels. No level automatically activates the next.

## Source and artifact bindings

| Artifact | SHA-256 |
| --- | --- |
| `experiments/017_a2_critical_pair_development/motif_contract_v1.py` | `5c86b0edacec55033f36f72665e4d2be3b9d534fa0cbc6408c4bc0f0f76619ee` |
| canonical 3-by-3 packing template | `9fe10baa9773e30abfb9a2e64fcc642e8c271dc7bff9f5ede05f98e9d4287443` |
| `experiments/017_a2_critical_pair_development/motif_taxonomy_contract_v1.py` | `d293cf84f0301669ed8e2b7942e08a5bba0495ce7126d64f61bad7dad0cba2bb` |
| canonical taxonomy | `dec455e901a90f6492ac27f233f0f0e4248ba1e24d7d694085be395954507e6e` |
| `experiments/017_a2_critical_pair_development/packing_matched_control_contract_v1.py` | `7847bac3b3a3109431bd2a76aaa7cf61ae44a7d779eb7f6f302ec8204d91c791` |
| canonical 4-by-5 structural-control record | `adada9f2894ffa1261ab719a5f4152706b8bd051eb72cd1d5215d85ad099c1d9` |
| `tests/test_experiment017_v3_strict_pair_optimizer.py` | `c3b88114baae06818552ed525e139f7167bd430493e760dacec1c25276d9d8d3` |
| packing-capacity transduction JSON | `7fad64fac45d90c18412caab961d0ddc26035ea7019731d7aad9e409cc9ddf5b` |
| packing-capacity transduction schema | `5085198b757903906f7a95ff790bdfc56ca4057899a2f53db70c0557874f44fd` |
| pure transduction gate implementation | `0ae0e731055e6bde22ac118da7966a05265165bf3858f8caf038bc5113103df3` |
| transduction protocol tests | `efa187ee198af0ae6b044e6b776aa6dfd4166e852576d6cece36c81d62a581ac` |
| amended V3 prefreeze protocol | `5de88d2dfc515922882099f8fa2a3b92d2d70b32628a06f69235a934e816153b` |
| development witness | `a8e8d814973f0861c54936bc666f8debb32ca32650ff0685b228a43375e2c9e4` |
| QEq packing-bridge successor | `9326e91df9ca795f0443e6e4a873cb3a5fc8c54cf45c0cf33b10231bf475e726` |

## Validation receipts

Focused integrated command:

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD='1'
$env:PYTHONHASHSEED='0'
python -m pytest -q `
  tests/test_a2_packing_capacity_transduction_protocol_v1.py `
  tests/test_experiment017_v3_strict_pair_optimizer.py `
  tests/test_experiment017_v3_motif_contract.py `
  tests/test_experiment017_v3_motif_taxonomy.py `
  tests/test_experiment017_v3_packing_matched_control.py
```

Result: `117 passed in 2.87s`.

Repository-wide commands:

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD='1'
$env:PYTHONHASHSEED='0'
python -m pytest -q
python -m ruff check .
```

Results:

- `1525 passed, 27 skipped in 307.17s`;
- Ruff: `All checks passed!`.

The 27 skips are Windows privilege/POSIX/Linux-only boundaries: symlink
creation, POSIX rename/ownership/custody/flock/hardlink/process-group
semantics, and the deliberately Linux-only launcher. They are not
Experiment017 failures. They must be exercised by the registered Ubuntu
no-skip lane before Linux/Fabric activation.

## Remaining gates

1. Prove and independently replay the scalable square-family lift over a
   preregistered range of sizes; reject any size with extra candidate escapes
   or legality drift.
2. Build the deterministic Stage-F finite parent/lift catalog and obtain at
   least 32 complete capacity pairs without outcome-based selection.
3. Resolve the executable matched-control design or prospectively remove the
   sham-null claim.
4. Freeze a simulator-supported homologous activity endpoint and its analysis
   bytes before outcome access.
5. Build source-exact chemistry demand graphs and test occurrence/enrichment
   over whole-parent partitions under frozen nulls.
6. Close G0 repository/license/remote/source custody and complete the Ubuntu
   no-skip plus generic-CSL B0 gates.
7. Run isolated Fabric Simulator mechanism and performance experiments only
   after activation.
8. Treat physical WSE-3 execution as a later, separately frozen claim level.
