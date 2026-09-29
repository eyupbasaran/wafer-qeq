# Research map and historical precedence

Every listed prefix is relative to `workspace/`. The machine-generated
`EXPERIMENT_INDEX.tsv` lists report/result/decision files throughout the selected
working trees, including repeated snapshots. `SOURCE_MANIFEST.jsonl` covers
every file in COMPLETE; hashes make byte-identical duplicates identifiable.

| Period / area | Main locations | Read with this scope |
|---|---|---|
| Early CSL, CG/BiCGStab and collectives | `cerebras-lab/`, `BiCGStab_2D_AllReduce_ParCoreLab/`, `sdk-examples-v2.10.0/`, course and presentation files | Teaching kernels and matched linear-algebra experiments; not all QEq |
| Chemistry acquisition and original QEq | `wafer-qeq/`, `waferqeq-lammps-export/`, `CEREBRAS_CHEMISTRY_RESEARCH_HISTORY.md` | CHO17/CHO105, solvers, exact routing, dual RHS, geometry, trajectories; history document ends 3 August |
| Generic compiler/scheduling/evidence gates | `wafer-qeq-g*`, `wafer-qeq-d*`, `wafer-qeq-m4/`, root D0/G1/M4/run003 artifacts and scripts | Preserve failed attempts and source-only gates; not automatic numerical acceptance |
| September profiling | `profiling_20260905/`, `report_20260908*`, `report_20260909*`, `report_20260910*` | Baselines, profiles, narrative reports and presentations |
| Research question/data/memory preparation | `research_question_20260909/`, `water3000_source_qualification_20260909/`, `water3000_memory_feasibility_20260909/`, `halo_transport_prototype_20260909/` | Provenance, matrix semantics, routing and fit studies |
| Overnight and 10 September | `overnight_research_20260910/`, `continuation_research_20260910/` | Generic SpMV, small arithmetic fixtures, true full-row data and early native probes |
| 11 September | `continuation_research_20260911/` | Temporal history, Kahan/checkpoint/scalar/reduction methods, accepted and rejected screens |
| 12–16 September | `continuation_research_20260912/`, `...0914/`, `...0915/`, `...0916/` | Full3000 operator, resident controller, code/memory, outline/split/pilot/clock/runtime work |
| 22–23 September | `continuation_research_20260922/`, `...0923/` | Checkpoint/stream/liveness fixes, row-owned transport, compensated arithmetic, memory and matched controls |
| 26 September | `continuation_research_20260926/` | Dense/sparse/SDK operator comparisons, numerical contracts, admission and full-solve candidate |
| 28–29 September | `continuation_research_20260928/` | Strong accurate SDK control, failed SDK full compiles, CHO105 selective repeated pairs, host predictor/preconditioner screens, final accepted full3000 solve |
| Operational controls | `vm_autostop_20260912/`, `vm_control_20260914/`, `vm_storage_review_20260911/` | Historical safety/state evidence, not permission to run |

## Naming traps

- `R1_1000` is water3000 at MD step1000, NOT a 1000-row system.
- The 192-row fixture is a principal submatrix, NOT a complete physical
  192-atom molecular system.
- 1000/1500 PE counts are not atom counts. A two-update pilot is not a full solve.
- Dense exchange refers to vector distribution; the original matrix is CSR.
- `PASS_COMMAND`, successful compile, `READBACK_ONLY`, accepted endpoint,
  complete custody and publication readiness are different milestones.
- Predeclared 10% follow-up and <=12H feasibility gates are resource decisions,
  not universal publication or numerical-accuracy criteria.

## Chronology wins over stale opening paragraphs

`RESEARCH_WINDOW_0000.md` was superseded by the extended window, and opening
paragraphs of `RESEARCH_WINDOW_1700.md` predate launch/completion. Read appended
sections and terminal acceptance records. The final deadline was 29 September
14:00 UTC, and the heartbeat is PAUSED. No later run is implied by this package.

The earlier theorem/novelty capability matrix contains both current and proposed
claims. Its own kill rules remain relevant; the later QEq solve does not silently
satisfy missing A2 separation, generic-engine validation or cross-workload gates.
