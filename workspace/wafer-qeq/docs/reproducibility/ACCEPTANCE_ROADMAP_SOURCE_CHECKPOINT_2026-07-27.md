# WaferQEq acceptance-roadmap source checkpoint

Date: 2026-07-27  
Scope: source, specification, and test containment only  
Activation status: no scientific evidence, simulator result, or hardware result
is activated by this record

## Candidate paper thesis

The strongest current thesis is a translation-validated compiler for recurring
irregular micro-multicast on a wafer-scale mesh. It jointly selects multicast
trees, packs link-compatible transfers, and enforces causal epochs for sparse
QEq operator applications. QEq is the flagship chemistry workload; repeated
sparse SpMV is the general systems abstraction.

The paper must eventually establish all three claims under frozen controls:

1. the joint compiler produces correct schedules and improves a registered
   objective over independently implemented baselines under common budgets;
2. chemistry-derived QEq demand graphs contain reusable structure that makes
   compilation and schedule persistence scientifically meaningful; and
3. the effect survives backend translation, Fabric Simulator execution, and
   a clearly separated WSE-3 hardware validation rather than being inferred
   from source tests.

## Checkpoint verdict

| Lane | Current verdict | Exact boundary |
|---|---|---|
| G0 repository and release custody | NO-GO | Owner decisions, initial reviewed commit/tag, remote, timestamp, and release inventory remain absent. |
| C0 QEq operator interchange v2 | SOURCE COMPLETE | Synthetic-only producer, schema, independent verifier, and red-team tests are implemented. Promotion awaits G0 and chemistry-bound C1 receipts. |
| B0 generic backend | SOURCE CANDIDATE | The Linux CI selection is frozen at exactly 262 tests with zero skips permitted. No Ubuntu execution receipt or qualified isolation launch exists. |
| B1 simulator timing parity | NO-GO | Backend observation, schema custody, fresh compiles, and timing protocol are not closed. |
| S1 scalable scheduler | PARTIAL GO | Q1 prepartitioned owner indexing and Q2 active-only payload enumeration passed post-fix red-team. Broader S1 remains NO-GO. |
| C1 chemistry cohorts | NO-GO | Chemistry sign-off and whole-parent, outcome-blind partitions are not frozen. |
| Experiment017 v2 | REJECTED | All 672 plans are rejected before construction because construction semantics are undefined; the immutable disposition also records current plan-local defects. |
| Experiment017 v3 | PREFREEZE PARTIAL | Transform and scalar contracts are implemented. Motifs, finite embeddings, schemas, independent reconstruction, feasibility catalog, and balanced table freeze remain. |
| D0a and later evidence gates | PROHIBITED | They cannot start before the prerequisite substrate and construction receipts exist. |

## Source results

The complete repository validation on Windows used deterministic Python
settings and disabled third-party pytest plugin autoload:

```text
python -m pytest -q --strict-markers -p no:cacheprovider
1407 passed, 27 skipped in 155.46s

python -m ruff check .
All checks passed!
```

All 27 skips were reported platform-specific Windows/POSIX or symlink
conditions. They are not accepted as the Linux B0 receipt; the exact Ubuntu
lane must pass all 262 selected tests with zero skips.

Focused validation:

- Experiment017 v2 disposition and v3 transform/scalar contracts:
  `73 passed`;
- repaired S1 Q1/Q2 plus counter, Experiment013 seal, and paper-evidence
  regressions: `45 passed`;
- B0 source-contract audit: `69 passed`, with one expected local Windows
  symlink skip in the focused audit; and
- repository-wide Ruff: passed.

An independent post-fix review found all seven prior Experiment017 contract
findings closed under the supplied invariants. It retained two downstream
Stage-F requirements: derive focal distances from bound coordinates, and bind
one prospectively derived, nonsearchable cluster seed per base cluster.

An independent scheduler review returned GO for the narrow Q1/Q2 substrate
and NO-GO for broader S1. Remaining S1 blockers are matching-v2, the
authoritative checked counter and structural ledger, and failure-path teardown
reconciliation.

## Content bindings

### Managerial and owner records

| Path | SHA-256 |
|---|---|
| `docs/paper/NEXT_MOVES_EXECUTION_PLAN_2026-07-26.md` | `54abe1450c46fce1f6e81587af2fa71f1f213c98db290ffc320cff383530589a` |
| `docs/reproducibility/G0_OWNER_DECISION_PACKET_2026-07-26.md` | `70e4ac6a73cf9599965745199e8da61167ef3b6a96bc3ceb60f7932d164023af` |
| `THIRD_PARTY.json` | `7bd603805edb52dd1c231bb3aac14bdf082d19dea2bd25fc1d0c53e14b0692b1` |

### C0

| Path | SHA-256 |
|---|---|
| `docs/paper/C0_QEQ_OPERATOR_INTERCHANGE_V2_2026-07-26.md` | `0edde17d0a2ed798f93f9f5bd01e0a0990d8da7ed47e4a6e13fed976cfcfc576` |
| `src/waferqeq_interchange/qeq_operator_v2.py` | `e9d59c4acc1c818ed497fcc41e0970c07c8da5198f31e6811f05bf6c11901aa9` |
| `tools/verify_qeq_operator_v2.py` | `76469204fdb383560d5b2c5815bf00d8042199c1db9d5e8fc3287e38a9895059` |
| `tests/test_qeq_operator_v2.py` | `b7bb6a7e8595d4a4b886490a3af36c2a0af2ce31eae7517fac004600fbe64ff3` |
| `tests/test_qeq_operator_v2_schema.py` | `907a41d0de888cd7d5e218874a65545d68bd5d11519f2aff903dc285ab9fc214` |
| `tests/test_verify_qeq_operator_v2.py` | `ec802efa4dd56710298c0af645e125ae55a6ab56f8200b9cfb4dab0d8bc598cd` |

### Experiment016 Linux source gate

| Path | SHA-256 |
|---|---|
| `docs/reproducibility/EXP016_FULL_LINUX_SOURCE_GATE_2026-07-27.md` | `a0069aa205c7cb30c8ce89cfc4df08a041d680b4bec641b218771fc924f11c7a` |
| `.github/workflows/python.yml` | `83f2fa256f8bf96f2572ba1058873c89331436efb872dfd10625eff2f01f6d25` |
| `tools/ci_artifact_contract.py` | `a88bd1c4365877d7478e3faade0c59059a10c5fb43db0fd33a9759e98fab5177` |

### Experiment017

| Path | SHA-256 |
|---|---|
| `experiments/017_a2_critical_pair_development/V3_DESIGN_PREFREEZE_PROTOCOL.md` | `30e090697e309bdf91825d7ebafd3e15cc24abf37e041ea4b7f6037b92e9c3d4` |
| `experiments/017_a2_critical_pair_development/v2_disposition.py` | `3eab56099a8f61672ac90ebd1ee606ea6652eed48b0a6af64c1e4ca80185e4b0` |
| `experiments/017_a2_critical_pair_development/transform_contract_v1.py` | `bd0160f8945c473cabcb70bfb53ba0a0ec54d1ea6ca39b8b4aa225ae7fe19f20` |
| `experiments/017_a2_critical_pair_development/construction_contract_v1.py` | `6907ecfff5442f0f3c65937764284def2a67e64fe8ff4c38e21f29e468608e10` |
| `experiments/017_a2_critical_pair_development/schemas/transform-record-v1.schema.json` | `b8465b18e32db3643fd4e20d4c67e855baa96919e0d508bbddbf73450315517c` |
| `tools/verify_experiment017_v3_transform.py` | `5cb8f540ec852bd6c88bcaf05aaec4526f5ba9d8e4561994f95fb85af7f105c6` |

The canonical v2 disposition record has SHA-256
`caaa32e6df01e9cc1a9958ddc2384be3234d823949c3c59c2c234b5f46156303`.
Its current local-defect audit records 73 unique defective bases and 163 unique
affected base/child cases.

### S1 Q1/Q2 repair

| Path | SHA-256 |
|---|---|
| `src/waferqeq_compiler/incremental_a12.py` | `a646675a2495d2f4472fcf29bfbf4949ab94d813f487b77fa8122028695f6a34` |
| `tests/test_incremental_a12_quadratic_repair.py` | `e4872c1dd9d519ce3ab4f7c6f9bb24cc4856930be968d682e4b0da0cc90eae49` |

## Immediate execution order

1. Close G0 using the owner decision packet.
2. Finish the outcome-free Experiment017 v3 motif, finite-embedding, witness,
   and independent reconstruction contracts.
3. Generate the complete feasibility catalog, red-team it, and select balanced
   literal v3 tables without reading schedules or outcomes.
4. Run the exact 262-test Ubuntu B0 source gate from the reviewed baseline,
   then qualify the external isolation launcher.
5. Freeze matching-v2, authoritative checked counters, structural ledger, and
   failure-path teardown; then close S1.
6. Freeze C1 chemistry definitions and whole-parent trajectory partitions.
7. Close B1 timing parity, then start D0a only after B0, B1, S1, C1, and v3
   construction receipts exist.

No simulator timing campaign, protected outcome, or WSE-3 performance claim is
authorized by this checkpoint.
