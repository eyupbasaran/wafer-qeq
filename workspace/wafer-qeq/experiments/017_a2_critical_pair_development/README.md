# Experiment 017: A2 critical-pair development

Status: v1 and v2 rejected before workload construction; prospective v3
design work is unactivated, unexecuted, and evidence-ineligible.

## Rejected v1 design

`A2-CP-DEV-v1` is retained for auditability but was rejected before any
workload was constructed or run. Its proposed nonfocal-background treatment
contains 10 of 48 `dev-cal-v1` rows and 48 of 192 `dev-oracle-v1-base` rows
with two total values and a nonzero background. Such rows cannot contain the
required two focal values plus background values. The v1 table also fails its
pairwise-balance gate.

The preserved v1 hashes are:

- manifest:
  `49bc16d22222b70a86b27721e0c8815a74911f7bf7e231081a67ba6b57eecc0f`;
- calibration case set:
  `45a2e909e8d40e9828f14a0858f1ec5a787d3dd226e88b1318102bae9e1fa2f4`;
- oracle-base case set:
  `9981a218bee0d054eb380d0c358f15f89858d87cd15c719c8525a6a047a88b16`.

V1 is not repaired in place. V2 uses new identifiers and namespaces.

## Rejected v2 design

`design_v2.py` deterministically constructs 672 content-addressed case plans:

- 96 budget-calibration plans in `dev-cal-v2`;
- 192 oracle bases plus 192 linked metamorphic children in `dev-oracle-v2`;
- 192 scaling-development plans in `dev-scale-v2`.

Every row reserves exactly two focal values and derives
`background_value_count = value_count - 2`, so a two-value row cannot carry
background traffic. Literal mixed-level tables and their balance audits are
bound into the manifest. The frozen manifest SHA-256 is
`5345dc3859a8db3241beac41037604fc758f97819c260760502842b957c84f29`;
the complete case-set SHA-256 is
`2b320d2546817b34b6b939ebccf787df3b7db4c59b675a0bce5317639e517990`.

Calibration is for budget selection only. It must not be used to estimate or
claim factor effects. Oracle and scale namespaces have separate registered
balance gates. The exact gates, table hashes, audit hashes, and claim boundary
are recorded in `V2_DESIGN_AMENDMENT.md`.

All plans remain `cohort=development`,
`status=development-candidate-unactivated`,
`execution_status=planned-unexecuted`, `activated=false`, and
`evidence_eligible=false`.

No workloads, optimizer runs, oracle labels, validation or held-out records,
CSL programs, Fabric Simulator results, WSE-3 results, or scientific result
artifacts exist for this design.

Subsequent review found that v2 does not define construction semantics. Under
the current v3 predicates, 73 bases have at least one known plan-local motif
domain, geometry, or exact-oracle-boundary defect, and 50 rectangular
transpose children require realized meshes different from their frozen axes.
Filtering those cases would invalidate the
frozen balance. V2 is therefore preserved but rejected as the scientific
corpus.

`v2_disposition.py` reconstructs the outcome-free disposition of all 672
plans. Its canonical ledger SHA-256 is
`caaa32e6df01e9cc1a9958ddc2384be3234d823949c3c59c2c234b5f46156303`.
The prospective replacement and its preconstruction gates are specified in
`V3_DESIGN_PREFREEZE_PROTOCOL.md`. V3 must use new identifiers, a
feasibility-first catalog, and new balanced tables containing only plans
known to construct before the table is frozen.

## Prospective v3 source boundary

V3 now has tested source-only transform, scalar, focal motif, taxonomy,
structural-control, square strict-pair family, exact optimizer, and pre-outcome
transduction contracts. The scientific primary is the distinct-source,
common-consumer square strict-pair family; its `m=1` member is the original
3-by-3 core, and exact source/production verification is registered at
`m=1,2,3`. The historical same-source 3-by-2 fixture remains
evidence-ineligible.

Current bindings are:

- amended prefreeze protocol:
  `342a7dda25638ac9783539fd907e31ff3c34ada9c7269093b09c67da6a99842d`;
- transform contract:
  `bd0160f8945c473cabcb70bfb53ba0a0ec54d1ea6ca39b8b4aa225ae7fe19f20`;
- transform-record schema:
  `b8465b18e32db3643fd4e20d4c67e855baa96919e0d508bbddbf73450315517c`;
- independent transform verifier:
  `5cb8f540ec852bd6c88bcaf05aaec4526f5ba9d8e4561994f95fb85af7f105c6`;
- scalar contract:
  `6fea41afa2df174f87496b6f609af40d1849d065928b69b27714fbb81107b4fa`;
- scalar tests:
  `19a41a46a1ca2caa64b9145f1b6f1c1c1e7bc6d1dd88a063997709bea0c95f02`;
- focal motif contract source:
  `5c86b0edacec55033f36f72665e4d2be3b9d534fa0cbc6408c4bc0f0f76619ee`;
- focal motif tests:
  `3d4e6a805a4e3badb4179e6de8c964a3f78b2d539ff9c28949f184740b1739f9`;
- canonical 3-by-3 packing template:
  `9fe10baa9773e30abfb9a2e64fcc642e8c271dc7bff9f5ede05f98e9d4287443`;
- taxonomy contract source:
  `d293cf84f0301669ed8e2b7942e08a5bba0495ce7126d64f61bad7dad0cba2bb`;
- taxonomy tests:
  `b3eea4335755945e2dcea133f7b943e22eb8c1aa23edf0bcee72f634fda99192`;
- canonical taxonomy:
  `dec455e901a90f6492ac27f233f0f0e4248ba1e24d7d694085be395954507e6e`;
- structural-control source:
  `7847bac3b3a3109431bd2a76aaa7cf61ae44a7d779eb7f6f302ec8204d91c791`;
- structural-control tests:
  `3440108d7c47921bf50b5787945323d869df1b3f31fcf05e228393e5b0f8d176`;
- canonical structural-control record:
  `adada9f2894ffa1261ab719a5f4152706b8bd051eb72cd1d5215d85ad099c1d9`;
- exact strict-pair optimizer regression:
  `c3b88114baae06818552ed525e139f7167bd430493e760dacec1c25276d9d8d3`;
- square strict-pair theorem:
  `docs/paper/EXPERIMENT017_SQUARE_STRICT_PAIR_THEOREM_V1_2026-07-27.md`;
- square-family producer:
  `experiments/017_a2_critical_pair_development/strict_pair_family_contract_v1.py`;
- independent square-family verifier:
  `tools/verify_experiment017_strict_pair_family.py`;
- square-family regression:
  `tests/test_experiment017_v3_strict_pair_family.py`;
- canonical square-family member `m=1`:
  `68420d78bf760146fc49ba015c8fe4e1335a93318b7c3a90df53942743897f7a`;
- canonical square-family member `m=2`:
  `8de649df248c58d1a3c29a4ef230fc0948b0001b22ae6602cdf79e4cc8534bb9`;
- canonical square-family member `m=3`:
  `782e2db057432d9f53ad585241ada5762624b5e0e1a36d9b268ae0b1fd739cb8`;
- canonical square-family registry:
  `1935961345c774ae462740f37f0bf16defc207327a1f9b7a30f8af073fb43207`;
- packing-capacity transduction JSON:
  `7fad64fac45d90c18412caab961d0ddc26035ea7019731d7aad9e409cc9ddf5b`;
- transduction schema:
  `5085198b757903906f7a95ff790bdfc56ca4057899a2f53db70c0557874f44fd`;
- pure transduction gates:
  `0ae0e731055e6bde22ac118da7966a05265165bf3858f8caf038bc5113103df3`;
- transduction tests:
  `efa187ee198af0ae6b044e6b776aa6dfd4166e852576d6cece36c81d62a581ac`;
- transduction narrative:
  `4eef1a45d00ecdebb98681f593189e1f8c9d2136f93618648fbf469514a1a9af`;
- development packing-capacity witness:
  `a8e8d814973f0861c54936bc666f8debb32ca32650ff0685b228a43375e2c9e4`;
- QEq packing-bridge successor:
  `9326e91df9ca795f0443e6e4a873cb3a5fc8c54cf45c0cf33b10231bf475e726`;
- strict-pair integration checkpoint:
  `b356ef0b3bb334fd2e452a7a6164bfdbaf163c33f44523a14bceb72e6d890902`.

The square-family regression independently reconstructs the source records and
solves all 48 fixed-path cells: `m=1,2,3`, payloads `p=1,2`, capacities `2p,p`,
and states `II,AI,IA,AA`. It agrees with the production exact fixed-tree
solver on every five-component objective. At capacity `2p`, bounded production
checks show A1 remaining at `II` and A2 reaching `AA` in one paired
`pruned-xy` move for every checked `(m,p)` pair.

At capacity `p`, A1 and A2 select byte-identical paths and objectives within
each checked pair, but the full production endpoint is scale-specific because
`congestion-priced-terminal-attachment` candidates appear at `m=2,3`:

- `m=1`: `IA`, with families `incumbent,pruned-xy`;
- `m=2`: `A0+C1`, with families
  `pruned-xy,congestion-priced-terminal-attachment`; and
- `m=3`: `I0+C1`, with families
  `incumbent,congestion-priced-terminal-attachment`.

The all-positive-`m` theorem applies only to the registered four-state
abstract neighborhood; it does not close the production candidate portfolio
or choose a capacity-`p` endpoint beyond the checked scales. These are
abstract/source/compiler development facts, not runtime or simulator outcomes.
The theorem's ordinary-transit and local-plus-transit packing remain runtime
legality obligations.

V3 remains unactivated. It still lacks the full scalable parent catalog,
finite lift/background construction, an executable production-bound matched
control, frozen homologous simulator endpoint, Linux/generic-CSL readiness,
runtime merge and packetization evidence, chemistry occurrence evidence,
complete-QEq Fabric Simulator results, and physical WSE-3 evidence. No runtime,
Fabric Simulator, chemistry-performance, or device claim is authorized by
these artifacts.
## Rectilinear and chemistry-occurrence successor slice

The 2026-07-27 successor slice adds:

- an exact positive-`(a,b,c)` rectilinear strict-pair theorem;
- an exhaustive 112-parent registry and outcome-blind 36-parent core;
- an authority-independent replay of all 1,792 registered abstract cells;
- a reproducible production-source probe with all-112 candidate coverage and
  144 optimizer cells over the core;
- bounded synthetic device-IR lowering checks for transit-plus-transit and
  resident-plus-transit packing; and
- an inactive, source-independent QEq occurrence-catalog contract.

The production-source primary checks use scientific objective vectors. All
three nonliteral-`AA` ties at capacity `2p` and the one capacity-`p`
schedule-byte mismatch remain explicit diagnostics; equal source objectives
do not imply equal runtime behavior.

The complete theorem, artifact hashes, validation counts, evidence ladder, and
current blockers are bound in
`docs/reproducibility/EXPERIMENT017_RECTILINEAR_OCCURRENCE_CHECKPOINT_2026-07-27.md`.
The durable development receipts are under
`evidence/experiment017-rectilinear-development-20260727/`.
Preview the canonical v2 manifest without writing an artifact:

```bash
python experiments/017_a2_critical_pair_development/design_v2.py
```

The command prints planned metadata only; it does not execute an experiment.
