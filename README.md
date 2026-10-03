# QEq / Cerebras research

## Current result: accepted CPU acceleration in actual MD — 3 October 2026

The [new result and manuscript](research/2026-10-03-openmm-accepted-cpu-md/README.md)
go beyond the earlier stopping-contract counterexamples. Exact-zero source
work elision accelerates an already accurate OpenMM CPU iterative control,
without changing its recurrence, native threshold, force field or PME settings.

- **Actual moving-electrode MD:** three 19,200-electrode/61,824-particle,
  continuous48fs pairs give **2.142–2.148x** speedups. Three-seed1ps campaigns
  at1,200electrodes give1.628–1.655x in water,1.591–1.618x with NaCl, and
  1.689–1.706x with equal-width,zero-TF electrodes at a symmetric1V difference.
  All twelve pairs have accepted, matching retained endpoint states.
- **Practical accurate controls:** all27endpoints in three balanced shared-frame
  blocks pass the same outer1e-4 gate. The candidate is2.099–2.122x faster than
  the matched accurate control and4.340–4.393x faster than the tested
  tolerance-tuned officialCG configuration. The latter is not an MD or
  compiler-independent speedup, held-out selection, or a global solver optimum.

Start with the [manuscript source](research/2026-10-03-openmm-accepted-cpu-md/evidence/research_1300_20261003_v1/manuscript_v1.tex),
[reproduction map](research/2026-10-03-openmm-accepted-cpu-md/evidence/research_1300_20261003_v1/REPRODUCTION_GUIDE.md),
and [complete evidence manifest](research/2026-10-03-openmm-accepted-cpu-md/MANIFEST.json).
The full raw increment is in the private
[October3 Release](https://github.com/eyupbasaran/wafer-qeq/releases/tag/openmm-accepted-cpu-md-20261003-v1);
the readable Git layer does not require downloading the large archive.

This is a software/numerical-engineering manuscript candidate, not guaranteed
publication acceptance. One host, short model-electrode trajectories,
partial-link research builds and no independent external replication limit
the claim. No new Krylov theorem, equilibrium physical improvement, GPU/WSE
result or custom full-size Cerebras speedup is established. The13:00Istanbul
October3 window is separately authorized; the historical closure below is not
the current window's status. No public submission or maintainer contact is made.

## Historical noon research window closure — 2 October

The authorized window ended at **09:00 UTC on 2 October 2026**, noon in
Istanbul. The [Turkish outcome](research/2026-10-02-window-closure/OUTCOME_TR.md)
separates the concrete defect findings from the unresolved publication case.
The [closure receipt](research/2026-10-02-window-closure/CLOSURE.json), completed
at 09:00:42 UTC, found no recognized local scientific runtime besides its
excluded observer, matched all six checked critical files, and verified the
prior private checkpoint. This was a name-filtered local census and critical
file check, not a fresh VM check, full archive audit or independent replication.
No new science began after the deadline. No later window is inferred.

## Historical critical review handoff — 2 October

The [later review addendum](research/2026-10-02-openmm-review-handoff/ADDENDUM_README.md)
compares the OpenMM result with the separately qualified legacy CONP/ME static
bonded-force omission. It also records a fresh five-archive custody check:
84,679 manifest rows, with no changed, missing or unlisted source files.
This small addendum is not inside the earlier compact ZIP and adds no new
solver or MD run. The [review upload receipt](research/2026-10-02-openmm-review-handoff/PUBLICATION_RECEIPT.json)
confirms the private Release and all five server-side asset digests.

The [review handoff](research/2026-10-02-openmm-review-handoff/README.md)
provides a **129,888-byte compact packet**, an updated
[Turkish Pro prompt](research/2026-10-02-openmm-review-handoff/evidence/openmm_review_handoff_20261002_v1/PRO_REVIEW_TR.md),
and an unsubmitted maintainer report draft. Its exact rational companion
checks three constructed stopping failures and scalar invariance on eight
SPD systems; nine tests and a separate 102-row arithmetic audit pass.
These are explanatory checks, not new OpenMM endpoints or a new algorithm.

The supported direction is a short numerical software verification case
study, not guaranteed publication readiness. External reproduction,
maintainer and production-platform review, and practical materiality remain
open. The failed disordered 1 V warm prediction and the later three exact
cold-zero violations remain distinct. No MD, public contact or submission
has occurred, and the authorized window ends at noon Istanbul on 2 October.

## Latest OpenMM disordered geometry and repair diagnosis

The [current checkpoint](research/2026-10-02-openmm-disorder-and-repair/README.md)
adds three exact default-tolerance violations on displaced electrode sheets:
cold PCG returns all-zero charges at eight times tolerance. Exact lattice
symmetry is therefore unnecessary for this cold-start failure. The earlier
prospective 1 V retained-history prediction on the same geometries failed,
including five of six charge-comparison controls, and is retained as negative.

A [6,228-byte minimal example](research/2026-10-02-openmm-disorder-and-repair/evidence/openmm_disordered_zero_artifact_20261002_v1/README.md)
uses the official API without a compiler or large archive. The
[manuscript source](research/2026-10-02-openmm-disorder-and-repair/evidence/openmm_manuscript_20261002_v1/manuscript.tex)
states the supported software-verification case and its publication gaps;
PDF compilation is unverified after an infrastructure failure. The full
10,503,898-byte incremental archive preserves all 310 new files, failures
included. Previous principal counts remain 504 native-PME endpoints, 460
passes and 44 violations, separate from the new studies and repetitions.

## Previous OpenMM gauge sensitivity and prospective boundary

The [current checkpoint](research/2026-10-02-openmm-gauge-boundary/README.md)
adds a registered size-boundary prediction, common-potential-shift failures
in CG and an exact saved-gradient audit. All 504 native-PME response endpoints
are reconciled: 460 pass and 44 violate the unchanged default tolerance. The
30 prospective boundary endpoints are counted separately. A
[7,657-byte public API reproducer](research/2026-10-02-openmm-gauge-boundary/evidence/openmm_warm_pair_artifact_20261002_v1/README.md)
supports first review without the large raw archive. The
[new Turkish Pro prompt](research/2026-10-02-openmm-gauge-boundary/evidence/openmm_followup_synthesis_20261002_v1/PRO_REVIEW_TR.md)
asks whether this is a research contribution or a strong bug report.

All twelve new studies, including blocked and failed work, are in a complete
6,359-file archive; every file was restored and hash-checked. Three of four
causal replays qualify, while the fourth miss remains preserved. There is no
external replication, production-platform validation, MD impact or guaranteed
publication readiness. The old QEq speedup and application-need limitations
are unchanged.

## Previous size and history dependent false convergence checkpoint

The [new OpenMM stopping-contract checkpoint](research/2026-10-02-openmm-contract/README.md)
adds a qualified native causal repair, non-overlapping planar counterexamples,
official Reference replication and a static response consequence around 1 V.
All 324 response endpoints have separate full-vector readback; fifteen violate
that direct model, all in original warm PCG. Twenty overlapping identical-charge
pairs give robust oracle-free contradictions in two sequences. A small three-case
reproducer needs no compiler or NumPy. These are Reference-only, same-host static
findings, not production MD impact, a new numerical method or guaranteed publication.
The full eight-study evidence is separate from the compact readable Git subset.

## Previous checkpoint: native constant-potential verification, 2 October

The [new native checkpoint](research/2026-10-02-native-conp/README.md) adds
compiled legacy CONP/ME stopping tests, independently reconciled static bonded
force loss and its isolated repair, 36 strong modern OpenMM controls, all
negative results, and 13 exact false-success witnesses among 64 CG/PCG arms
of a 96-context current OpenMM stress test. No MD, production-chemistry effect,
new algorithm, or publication readiness is claimed. A causal native OpenMM
repair study is separately in progress and is not part of this checkpoint.
Complete raw custody and the Git-readable subset are explicitly distinguished;
historical sources, branches and Releases remain preserved.

## Previous checkpoint: CONP/ME feasibility and revised Pro prompt

Use the [current Turkish Pro prompt](reviews/2026-10-02-pro-v2/PROMPT_TR.md)
and [compact reading packet](reviews/2026-10-02-pro-v2/README.md). The
[separate local study](workspace/conp_neutrality_feasibility_20261002_v1/DECISION.md)
finds a post-neutrality unconditional epsilon mutation in a pinned older
CONP/ME plugin and reconciles its effect on supplied input charges. It is a
software-consistency lead, not a compiled/MPI/MD result, physical failure,
speedup or publication-ready contribution. The [original FP32 E1 gate](workspace/research_noon_20261002_v1/E1_DECISION.md)
did not pass within the reviewed scope. Old experiments and packets remain
unchanged; no new long experiment is admitted.

## Independent Pro review

Start with the [2 October Turkish review prompt](reviews/2026-10-02-pro/PROMPT_TR.md)
and [small source packet](reviews/2026-10-02-pro/README.md). The
[latest snapshot](reviews/2026-10-02-pro/SNAPSHOT.md) adds the preserved local
application-need plan and bounded arithmetic check to the unchanged completed
experiments. E1 application need remains unestablished; no new solver, benchmark
or MD result is added. The prompt asks for a decisive continue, reframe, pivot
or stop judgment and a conditional 24-hour plan. It does not authorize science
or extend any window. The [1 October review](reviews/2026-10-01-pro/README.md)
remains preserved. Selected text is not full raw evidence.

**Historical window closure: 1 October 2026 at 09:00 UTC / 12:00 Istanbul.**
The separately preserved [2 October local plan](workspace/research_noon_20261002_v1/PLAN_TR.md)
records a later bounded follow-up ending 2 October at 09:00 UTC / 12:00 Istanbul.
This handoff does not renew that deadline or assert a current VM state.

The [closure and next decisive study](workspace/window_closure_20261001_v1/HANDOFF.md)
preserve the supported engineering result and remaining publication gates.
Final byte custody passed; at 12:00 Istanbul the pinned VM census was idle with
shutdown unarmed. The VM was left running, not stopped. This handoff does not
perform a new live VM check; the recorded state must not be treated as current.
No new solve, cross-runtime audit or remote science was launched in closure.
Publication readiness remains unestablished; the September heartbeat is paused.

The [complete local restoration check](workspace/lattice_restoration_20261001_v1/RESULT.md)
now verifies every original file of the combined archive, repeats all1,828
component arithmetic checks, and reconciles all840 saved solver outputs from
restored scientific data. It discovered one missing26,819-byte development
fixture; the exact prior-Release file is supplied as a small additive supplement.
With that supplement the original qualification passes. Both the initial missing
dependency and a timing-metadata comparison repair are preserved. This closes
the same-host restoration gap, not fresh-machine or external replication.

The [stopping-contract review and next contribution gate](workspace/stopping_contract_review_20261001_v1/REVIEW.md)
separate our represented-FP32 acceptance policy from the pinned upstream
LAMMPS double-precision QEq path. The observed reduction-dependent rejections
are not evidence of a LAMMPS production bug. The defensible hypothesis is
low-overhead certified stopping for a declared mixed-precision contract;
new chemistry, repeated complete cost, practical exact controls and native
benefit remain unestablished. No additional solve campaign fits the remaining
registered bounds. This source-only review is preserved separately in
`research/stopping-contract-scope-v1`; all original numerical evidence is unchanged.

The [low-overhead exact filter and complete solver integration](workspace/lattice_solver_integration_20261001_v1/RESULT.md)
now preserve **1,828 exact component decisions and 840 accepted solver endpoints**.
Every certified noncertificate numerical array (4,536 arrays across420 endpoints)
matches the prior interval-certified own-history run. All420 exposed real
vectors use a proven exact-FP64 fast path; five-repeat predicate-call ratios
are roughly0.09–0.20 versus the original interval certificate. Wide-exponent
synthetic groups can be slower. Full five-method case timing remains a single
pair: AuO is10.1967% shorter, but two cases are longer and reliable complete
solver speedup is not established. The exactness argument is established
arithmetic, not new mathematics. Full raw evidence is in the separate
`research/lattice-certified-integration-v1` branch and private Release.

The [own-accepted-history qualification](workspace/certified_own_history_20261001_v1/RESULT.md)
now accepts all **840 endpoints**, using each policy's own last four accepted
charges on all five existing sequences. AuO avoids twenty corrections and
twenty-one H products (2134 to 2113); the extra saved H is one fewer FSAI update
after history propagation. Forty-two predicted initials change, all within
AuO; independent correctness remains satisfied. The other four cases save no
H. This is exposed-data solver-history qualification, not MD feedback, new-seed
evidence, replicated timing superiority or publication-ready novelty. Complete
evidence is in `research/certified-own-history-v1` and its dedicated private Release.

The [three-repeat gate measurements](workspace/certified_gate_timing_20261001_v1/RESULT.md)
now preserve **2,520 independently accepted endpoints**. AuO's five-control
whole-case bracket is shorter in all three pairs (median 4.3514%); the other
four cases are longer in every pair and save no H products. These are exposed
fixed-start host measurements, not a general or native speedup. The [new-seed
own-history attempt](workspace/prospective_neutrality_20261001_v1/RESULT.md)
stopped at the unchanged remote disk floor; its complete partial evidence is
preserved and it produced zero new-seed candidate endpoints. No old data was
deleted, resources resized, or failed launch retried. Both outcomes are kept in
the dedicated `research/certified-gate-timing-v1` branch and private Release.

The [fixed-start solver integration](workspace/certified_gate_integration_20261001_v1/RESULT.md)
now preserves **840 independently accepted endpoints** across two neutrality
policies and all five controls. Certified neutrality avoids twenty prefix
corrections and twenty extra H checks on four exposed AuO frames; all shared
pre-correction traces match. The other four cases save no H calls. One timing
pair per case does not establish speedup, and current outputs do not feed later
starts. The [next gate](workspace/certified_gate_integration_20261001_v1/NEXT_GATE.md)
is genuinely unexposed input and own-history relevance, subject to full bounds.
This is a narrow solver-work consequence, not publication-ready novelty.

The [certified neutrality predicate](workspace/certified_neutrality_filter_20261001_v1/RESULT.md)
now passes all **420 exposed real vectors and 640 prospective synthetic inputs**,
with zero false acceptances or rejections against exact arithmetic. Every real
vector takes certified interval acceptance; 112 synthetic boundary cases require
exact integer fallback. An independently implemented checker verifies 3,847,304
subtree enclosures. This is a qualified host component, not a new solver, native
WSE implementation, speedup or general numerical-method novelty. Its [planned
integration gate](workspace/certified_neutrality_filter_20261001_v1/NEXT_GATE.md)
is now qualified in the limited fixed-start study above; general benefit remains open.

The [unchanged-vector reduction diagnostic](workspace/neutrality_reduction_decisions_20261001_v1/RESULT.md)
now verifies all **420 vectors and 2,520 policy decisions**. Exact neutrality
accepts every real vector; historical NumPy FP32 falsely rejects 20 and serial
FP32 falsely rejects 51. Kahan, fixed pairwise FP32 and accurate FP64 agree with
the oracle on this exposed set, but all five rounded policies falsely accept a
constructed boundary witness. There are 171 distinct real vectors and no
exact-negative real examples, so a real false-acceptance rate is not estimable.
This isolates gate arithmetic without changing charges or performing an H product.
Its [prospectively specified follow-up](workspace/neutrality_reduction_decisions_20261001_v1/NEXT_GATE.md)
was the certified decision filter now qualified above. This is an established
technique whose QEq-specific value and publication novelty still need demonstration.

The [fixed simple-neutrality control comparison](workspace/neutralization_simple_controls_20261001_v1/RESULT.md)
now covers all **420 saved endpoints and 2,100 rule classifications**. Prefix
passes the frozen joint gate in 20/20 eligible records, accurate mean subtraction
in 5/20, and three scalar compensation rules in 0/20. Crucially, all twenty
uncorrected baselines and all twenty mean-subtracted vectors already satisfy
independent accuracy. The advantage is compatibility with the original FP32
gate, not greater mathematical accuracy. These are nine unique vectors from
four exposed AuO frames, not twenty independent chemistry samples. All raw
evidence and preparation failures are retained in the [access guide](workspace/neutralization_simple_controls_20261001_v1/README.md).
Reliable finite-precision acceptance is a candidate research direction; no
solver speedup or publication-ready novelty is established.

The [matched lifecycle intervention](workspace/controller_lifecycle_intervention_20261001_v1/RESULT.md)
now preserves **3,600 independently accepted endpoints** across 40 fresh processes.
All 38,880 raw-array comparisons to the parent are exact. Explicit callback-edge
release removes observed return-time retention (1,800/1,800 legacy returns vs
0/1,800 release returns), but does not remove position-associated timing variation.
Whole-shard median wall savings are -0.1063% on water and +0.6302% on AuO, with
mixed signs; no algorithmic or statistical superiority is claimed. Read the
[cost-scope limitation and complete evidence guide](workspace/controller_lifecycle_intervention_20261001_v1/README.md).
The lossless private Release retains every original pathname, including failures,
while storing identical bytes once. Publication readiness remains unestablished.

The [controller-release qualification](workspace/controller_release_qualification_20261001_v1/RESULT.md)
now preserves **420 independently accepted, numerically unchanged endpoints**:
4,536 raw trace arrays match the original qualification, and all three observed
owned objects are released at every paid frame boundary. The [complete cost
diagnosis](workspace/lattice_cost_diagnostic_20261001_v1/RESULT.md) separates
small-case direct-control losses from larger-case position-associated timing
variation. A synthetic callback-cycle witness supplies a concrete mechanism
to test, not proof of the historical timing cause. The lifecycle change is
qualified; the later paired timing intervention is summarized above. No new algorithmic
speedup, native deployment or publication readiness is claimed.

The [complete qualified five-case comparison](workspace/lattice_endpoint_controls_20261001_v1/RESULT.md)
now contains **2,100 independently accepted endpoints**, after a separate
420-endpoint correctness qualification. A common, fully paid adjacent-FP32
endpoint correction resolves the AuO coverage barrier without changing gates.
FSAI satisfies the registered superiority criterion against the fastest-median
alternative in **none of the five cases**. All inputs, raw traces, preceding
repair probes and preparation failures are preserved in the [complete evidence
access guide](workspace/lattice_endpoint_controls_20261001_v1/README.md).
This completes host comparison coverage; it establishes neither general
FSAI speedup, native qualification nor publication-ready novelty. Earlier
failures below retain their original outcomes.

The [bounded endpoint-correction follow-up](workspace/neutralized_controls_20261001_v1/RESULT.md)
repairs exposed AuO frame 6 but fails at frame 13: its two-pass projection is
a bitwise fixed point, so more identical retries cannot help. Of 2,100 planned
endpoints, 914 were recorded (913 online passes and one rejection); 1,186 were
not run. All 900 completed water/CHO traces independently pass and are byte-identical
to the preceding study. Their timing differences are not an algorithmic benefit
of correction. [Complete evidence access](workspace/neutralized_controls_20261001_v1/README.md)
preserves the failure and exact cycle witness. Neither full new-chemistry coverage
nor publication-ready method novelty is established.

The [matched projected-CG study](workspace/matched_projected_controls_20261001_v1/RESULT.md)
now preserves **900 independently accepted water/CHO endpoints** and a known
AuO frame-6 online rejection. The five-case campaign stopped: 907 of 2,100
planned endpoints were recorded, and FeOH3/ZnOH2 performance was not run.
FSAI passes the CHO consistency criterion against matched Jacobi and MINRES,
but direct Cholesky is faster; water iterative comparisons fail consistency
despite favorable medians. Exact saved-vector analysis attributes the AuO
neutrality disagreement to FP32 projection/summation; the original rejection
is unchanged. [Complete evidence access](workspace/matched_projected_controls_20261001_v1/README.md)
retains the failed audit and all post-hoc limitations. No native speedup or
publication readiness is established.

The [new chemistry source qualification](workspace/new_chemistry_sources_20261001_v1/RESULT.md)
adds all 48 prescribed frames from AuO960, FeOH3-105 and ZnOH2-105. Nine source
runs pass exact stock/exporter and repeated-export equality, numerical source
checks and separate represented-H32 reference construction. All evidence is
retrieved and receipt-acknowledged; no case is discarded. This source study
contains no candidate performance; the later partial comparison is above. No physical chemistry or publication
readiness claim is implied. Raw evidence is preserved in a separate private
[Release](https://github.com/eyupbasaran/wafer-qeq/releases/tag/research-new-chemistry-sources-2026-10-01).

The [strong library-control comparison](workspace/library_controls_20261001_v1/RESULT.md)
adds **900 independently accepted endpoints**. All 360 frozen PCG traces remain
bitwise equal after hoisting adapter preparation. Water FSAI takes 8.522 seconds
per sequence at the median, versus 6.774 for library-return MINRES and 6.940 for
projected CG; the MINRES-versus-FSAI water consistency gate fails because one
paired repeat reverses the ordering. CHO direct Cholesky is fastest. These
controls narrow the earlier FSAI claim: fewer H products do not establish best
CPU performance. Precision and stopping policies differ, and no native or novel
method speedup is established. The [access guide](workspace/library_controls_20261001_v1/README.md)
links complete raw evidence, including failed validation/observation captures.

**Earlier every-update diagnostic in this window:**
The [every-update control comparison](workspace/equal_stop_controls_20261001_v1/RESULT.md)
adds 576 online endpoints: 568 independently accepted, eight rejected CHO
MINRES endpoints (two frames repeated four times). In that study all iterative arms get
the same paid acceptance opportunity after every update. Water FSAI is faster
than the three tested host controls; CHO direct Cholesky is the fastest accepted
arm. This is an instrumented diagnostic, not strongest-CPU or native speedup:
PCG adapter construction was paid inside each solve, and every-update
checking is deliberately expensive. No publication-ready new method is claimed.
The [access guide](workspace/equal_stop_controls_20261001_v1/README.md) links
all source, audits, failed outcomes and the complete raw-evidence Release.

**Previous window closed at30 September2026 05:00 UTC /08:00 Istanbul.**
The [final closure record](workspace/research_window_closure_20260930_v1/FINAL_STATUS.md)
preserves accepted findings, remaining publication gaps and the fresh pinned
idle/unarmed VM observation. No automatic shutdown was performed. The new window
above is separately user-authorized. The publishable-new-contribution goal remains unproved.

**Important control limitation:** the [post-campaign stopping-scope review](workspace/minres_stopping_scope_20260930_v1/INTERPRETATION.md)
shows that all108 MINRES runs stop at periodic checks, while FSAI can additionally
check intermediate recursive candidates. The measured MINRES comparison has
equal final gates, **not equal stopping opportunities**. Its reported savings
are implementation-specific and cannot isolate factor/algorithmic efficiency;
an equal-trigger comparison was then unmeasured. The new every-update study above
addresses that specific gap with its own limitations. The earlier Jacobi construction
result and all numerical acceptances are unchanged.

Start with the [updated technical synthesis](workspace/overnight_synthesis_20260930_v2/REPORT_DRAFT.md)
for the full positive-and-negative story through 30 September 04:38 UTC. It
incorporates the measured host benefits while retaining the native-fit failures,
stronger arithmetic controls and publication gaps. It is a review draft, not a
certified submission-ready paper. Previous frozen reports remain unchanged.

The [fixed standard MINRES host control](workspace/standard_minres_control_20260930_v1/RESULT.md)
now adds216 independently accepted endpoints. In a new paired campaign,
dense-gather fixed FSAI has20.96% lower total-method median time on Water3000
and15.23% on CHO105 than the specified diagonal-preconditioned FP64 MINRES KKT
implementation. Both registered consistency gates pass. This is an
instrumented, setup-inclusive comparison on already-seen data, **not** a
best-CPU, new-method or native speedup claim. The [complete new raw Release](https://github.com/eyupbasaran/wafer-qeq/releases/tag/research-standard-minres-host-2026-09-30)
and [access guide](workspace/standard_minres_control_20260930_v1/README.md)
preserve every repeat and the different recurrence/precision/timing limitations.

The new [exact dense-gather construction experiment](workspace/fsai_dense_gather_20260930_v1/RESULT.md)
provides a positive, bounded host result: all 324 endpoints are accepted, and
total-method median savings versus matched Jacobi are **14.84% on Water3000**
and **11.15% on CHO105**. Both pass the registered three-repeat consistency gate.
Every saved solver trace remains identical to its earlier fully replayed
counterpart. Against original FSAI, water saves 7.56% and does **not** pass the
10% condition. The intervention trades a paid 72 MB dense temporary for cheaper
construction; it is not a novel solver, native speedup or submission-ready paper.
The [access guide](workspace/fsai_dense_gather_20260930_v1/README.md) links the
complete new raw evidence in its private Release. Old results and failed gates
below remain unchanged; do not compare clocks across separate campaigns.

The [retrospective host cost diagnostic](workspace/host_cost_diagnostic_20260930_v1/RESULT.md)
now explains why fewer H products did not yield robust total savings. On water,
additional non-solve costs consume 81.74–84.87% of the solve saving, predominantly
factor construction. CHO's favorable repetition also includes a large common
preprocessing timing difference; its physical cause is unrecorded. All 648 raw
cost records and six disjoint differences reconcile, including a separate
Decimal check. Original timing gates still fail; hypothetical setup savings
are not measurements or a new speedup. [Report addendum](workspace/host_cost_diagnostic_20260930_v1/REPORT_ADDENDUM.md).

For executable saved-evidence review, use the
[host replay dependency restoration guide](workspace/host_recurrence_dependencies_20260930_v1/README.md).
A Git clone alone omits 949 raw dependencies, all already present in the E1/E2
private Release ZIPs. The new small helper restores and hashes them without
uploading another large archive. The restored tree passes the 1,638-source /
648-record custody reconciliation and seven synthetic tests. This is local
restoration, not another real arithmetic replay or external replication.
Reading the reports in GitHub requires no binary download or large Pro upload.

The latest [saved-host recurrence replay](workspace/host_recurrence_replay_20260930_v1/RESULT.md)
closes a specific numerical evidence gap: all 216 repetition-zero E1/E2 host
trajectories reproduce bitwise, including 4,551 H products and 2,142 G/GT
products; 432 further repetition traces match arraywise. A separate check binds
all 648 records to their inputs/history and 1,638 source identities. This is
same-author host replay, not a new solver, native replay or external replication.
The [report addendum](workspace/host_recurrence_replay_20260930_v1/REPORT_ADDENDUM.md)
updates the older replay limitation. Failed timing/native-fit gates and the
unestablished publication contribution are unchanged.

The latest [contribution review](workspace/literature_claim_audit_20260930_v1/README.md)
connects seven candidate claims to their strong controls and nearest identified
primary literature. A [technical report draft](workspace/literature_claim_audit_20260930_v1/TECHNICAL_REPORT_DRAFT.md)
now explains the accepted results and negative findings together. Two local
checks reconcile selected saved comparisons and identify sixteen source files;
they do not repeat all numerical audits. This is a reviewable case study, **not
a submission-ready paper or a newly demonstrated method**. No new science run
or VM action was taken for this review. The proposed future predictive-cost
question remains unvalidated and is not an admitted campaign.

This branch adds two necessary negative controls: the
[fixed sparse certificate condition fails on water3000](workspace/sparse_certificate_screen_20260930_v1/RESULT.md),
and [a validated direct reference beats the correction checker](workspace/direct_reference_control_20260930_v1/RESULT.md)
in the matched local incremental comparison. With the common certificate
already available, water medians are 0.581 seconds for dense reference checking
versus 1.510 seconds for stationary FSAI checking; every arm classifies all
inputs correctly in all three repeats. Expensive common inverse certification
and FSAI construction are not included in these incremental timings. This is
not an end-to-end or native speedup. The implemented reference-free route has
no demonstrated economic advantage here; publication readiness remains false.

The preceding branch added [certified charge-error enclosures for the represented QEq systems](workspace/charge_certificate_20260930_v1/RESULT.md).
Under explicit classical IEEE binary64 integer-dot assumptions, rational
inverse-defect bounds certify all seven preserved endpoints below 1e-6 and
all eight constructed stress vectors above it at their decisive checkpoints.
The candidate loads no reference charge vector. A separate implementation
checks the full inverse defects; direct rational arithmetic independently
recomputes 30 decisive states and rechecks bound algebra for all 150 states.
This does not certify the physical model or absent runtime matrix readback.
The water certificate setup costs 18.74 host seconds and substantial dense
storage in one observation. No total-cost advantage, new theorem, native
speedup or publication-ready contribution is established.

The preceding branch added [reference-free correction feasibility](workspace/charge_check_correction_20260930_v1/RESULT.md)
and [projected CG controls](workspace/charge_check_pcg_20260930_v1/RESULT.md).
Both FSAI variants provisionally validate all seven preserved endpoints and
accept none of eight constructed stress vectors. Jacobi-CG cannot validate
the endpoints within the fixed budget. Constants and arithmetic remain
uncertified in that historical study; the new certificate above closes only
the represented-system enclosure gap. Neither study establishes a speedup. All 300 saved
states across the two studies pass separate implementation audits. Factor,
inverse setup, additional H products and reductions remain charged.

This branch adds an [exact-checked residual acceptance diagnostic](workspace/residual_charge_diagnostic_20260930_v1/RESULT.md).
Constructed FP32 vectors pass the online residual and neutrality gates while
missing the charge-error gate by 2.91 times on CHO105 and 9.93 times on water3000.
These are algebraic stress vectors, not native solver failures. All seven actual
endpoints remain accepted. The result supports separate charge verification;
it is not a new speedup or a publication-ready method.

This branch adds an [SDK-free raw endpoint reader](RESEARCH_FOCUS.md).
The [13.3 MB reviewer ZIP](workspace/endpoint_reader_20260930_v1/release-v1/QEQ_REVIEW_COMPACT_20260930_v1.zip)
recomputes all seven preserved native endpoints using only Python and NumPy.
It passed 24 tests both before and after extraction. Start with the
[result and exact run command](workspace/endpoint_reader_20260930_v1/RESULT.md)
and [claim boundaries](workspace/endpoint_reader_20260930_v1/bundle-v3/CLAIMS.md).
It is a selected subset, not the full archive or a new publication-quality result.

The preceding branch records the [full-size accurate SDK physical0 specialization](workspace/sdk_physical0_specialization_20260930_v1/RESULT.md).
**The one complete-image compile still fails PE-memory linking; no simulator ran.**
All 1026 terminal receipt files are verified and ACKed. Removing legacy ordered
code is not sufficient for this integration; source byte savings are not a fit
certificate. No custom full-size speedup or publication-ready contribution is
established. Prior results below are preserved.

The previous branch records the accepted ordinary FP32 control.
**CHO105 ordinary passes at 3,492,203 root cycles; selective uses 3,492,173.**
The difference is only 30 cycles (0.00085906%): no meaningful selective advantage
over ordinary FP32 is established. The earlier 5.8279% accurate-control saving
is preserved but does not establish superiority to ordinary arithmetic.
One new compile and one cold simulator session are fully retrieved and ACKed.

The preserved [E3e compact-controller compile result](workspace/fsai_compact_control_compile_20260929_v1/RESULT.md) remains:
**FAIL_LINK_MEMORY: one full-image compile, zero simulator sessions.** The shared
controller does not make the frozen ABI31 integration fit. All 98 terminal
receipt files are retrieved, verified and ACKed; nine adapter tests pass and
602 predecessor evidence files remain exact. Verbose output is preserved but
its interleaved symbol tables do not certify exact overflow or PE attribution.
Stop this compact-controller attempt. The E3d design remains a historical snapshot.

The preserved E2 CHO105 transfer and native-feasibility decision remains:
288 independently accepted host endpoints, substantial H-work reduction, but
**all robust host-benefit gates failed; the latest integrated factor image also
fails its native link-memory gate, and native performance is unmeasured**.
The complete incremental E2 archive is only **26.3 MB**, separate from the large
historical archive. The previous research catalog below is retained as history.

Private, evidence-backed research archive. **Updated through 30 September 2026.**
This repository includes successes, negative results, failed compilations,
source snapshots and the limitations attached to every scientific claim.

## Start here / Buradan başlayın

- [Latest direct-reference control and fair cost boundary](workspace/direct_reference_control_20260930_v1/RESULT.md)
- [Sparse certificate screen and exact negative witness](workspace/sparse_certificate_screen_20260930_v1/RESULT.md)
- [Independent control audit and all repeated timings](workspace/direct_reference_control_20260930_v1/audit-v1/result.json)
- [Latest certified charge enclosures, costs and publication gaps](workspace/charge_certificate_20260930_v1/RESULT.md)
- [Certificate assumptions and mathematical derivation](workspace/charge_certificate_20260930_v1/PROTOCOL.md)
- [Independent exact decision audit](workspace/charge_certificate_20260930_v1/decision-audit-v1/result.json)
- [Latest physical0 specialization result and stopping decision](workspace/sdk_physical0_specialization_20260930_v1/RESULT.md)
- [Complete new compile custody audit](workspace/sdk_physical0_specialization_20260930_v1/terminal-audit-v1/result.json)
- [Source-only removal and prospective gates](workspace/sdk_physical0_specialization_20260930_v1/PROTOCOL.md)
- [Further native comparison admission limits](workspace/sdk_physical0_specialization_20260930_v1/FOLLOWUP_ADMISSION_LIMITS.md)
- [Publication route screen and unresolved scientific requirements](workspace/sdk_physical0_specialization_20260930_v1/PUBLICATION_ROUTE_SCREEN.md)
- [Latest ordinary control result and research decision](workspace/ordinary_control_20260930_v1/RESULT.md)
- [Six accepted saved records and computed comparison](workspace/ordinary_control_20260930_v1/comparison-v1/result.json)
- [Ordinary numerical and runtime custody join](workspace/ordinary_control_20260930_v1/terminal-join-v1/result.json)
- [Complete new evidence and reproduction boundaries](workspace/ordinary_control_20260930_v1/REPRODUCIBILITY.md)
- [Preserved E3e negative result and research decision](workspace/fsai_compact_control_compile_20260929_v1/RESULT.md)
- [Complete E3e custody audit](workspace/fsai_compact_control_compile_20260929_v1/terminal-audit-v1/result.json)
- [E3e preserved evidence and safe local reproduction](workspace/fsai_compact_control_compile_20260929_v1/REPRODUCIBILITY.md)
- [Historical E3d design decision before compilation](workspace/fsai_compact_control_design_20260929_v1/DECISION.md)
- [Control-sharing design, complete buffer ledger and limitations](workspace/fsai_compact_control_design_20260929_v1/DESIGN.md)
- [E3d reproducible local source tests and evidence](workspace/fsai_compact_control_design_20260929_v1/REPRODUCIBILITY.md)
- [Preserved E3c link-memory failure and audited evidence](workspace/fsai_native_compile_20260929_v2/RESULT.md)
- [Complete E3c evidence and reproduction boundaries](workspace/fsai_native_compile_20260929_v2/REPRODUCIBILITY.md)
- [Preserved E3b pointer failure and then-uncompiled correction](workspace/fsai_native_compile_20260929_v1/RESULT.md)
- [Complete E3b exact-byte evidence and local tests](workspace/fsai_native_compile_20260929_v1/REPRODUCIBILITY.md)
- [Preserved E3a transport design and limitations](workspace/fsai_native_transport_design_20260929_v1/TRANSPORT_DESIGN.md)
- [E3a exact-byte manifest and reproduction guide](workspace/fsai_native_transport_design_20260929_v1/REPRODUCIBILITY.md)
- [Preserved E2 decision and limitations](workspace/fsai_cho_feasibility_20260929_v1/DECISION.md)
- [E2 independent release review](workspace/fsai_cho_feasibility_20260929_v1/FINAL_REVIEW.md)
- [E2 complete evidence release (26.3 MB)](https://github.com/eyupbasaran/wafer-qeq/releases/tag/research-fsai-cho-e2-2026-09-29)
- [Previous E1 reuse decision](workspace/fsai_reuse_decision_20260929_v1/DECISION.md)
- [Current results and limitations](research/reading-guide/02_CURRENT_FINDINGS.md)
- [Independent-review prompt (Turkish)](research/reading-guide/01_PRO_REVIEW_PROMPT_TR.md)
- [Research history map](research/reading-guide/03_RESEARCH_MAP.md)
- [Claim boundaries](research/reading-guide/04_CLAIM_BOUNDARIES.md)
- [Experiments and primary evidence](EXPERIMENTS.md)
- [Branch organization](BRANCHES.md)
- [Complete evidence release](https://github.com/eyupbasaran/wafer-qeq/releases/tag/research-snapshot-2026-09-29)
- [Small research-reader ZIP](https://github.com/eyupbasaran/wafer-qeq/releases/download/research-snapshot-2026-09-29/QEq_Research_Reader_20260929.zip)

**Pro model için:** Küçük araştırma-okuma ZIP'iyle başlayın. Bütün Markdown
raporlarını ve seçili sonuç kayıtlarını içerir; büyük ham matris/iz/ELF
dosyalarının yerine geçmez. Önce güncel bulguları, sonra tarihî raporları okuyun.
Eski raporlardaki “henüz tam çözüm yok” gibi ifadeler kendi tarihlerine aittir.

## What has actually been established?

| Result | Supported scope |
|---|---|
| Frozen ABI27 dense-exchange water3000 cold QEq solve | One independently accepted complete **simulator** run; 52 updates, 5 true-residual checks, 57 H products |
| Recorded common-root bracket | **26,029,679 cycles**; includes cold setup/solver work, excludes initial BOOT reduction and final broadcast tail; not host-to-return latency |
| CHO105 selective accumulation | Replicated **5.8279%** saving against the best preserved accurate control; only **0.00085906%** against the new accepted ordinary control (one run), with historical-comparison caveats |
| CHO105 ordinary control | One accepted ABI32 cold solve, **3,492,203 cycles**; no meaningful selective-policy performance advantage established |
| Strongest accurate full-size two-H control | SDK-derived parallel-Neumaier remains faster than custom dense/sparse controls |
| Custom full-size speedup | **Not established**: no matched, accepted complete SDK control solve |
| Publication-ready contribution or physical-WSE result | **Not established** |

The long-solve research window ended at **2026-09-29 14:00 UTC**. The user later
authorized research until **2026-09-30 05:00 UTC / 08:00 Istanbul**; see the
[separate overnight scope](workspace/research_overnight_20260930_v1/WINDOW.md).
The E3b, E3c and E3e one-shot compiler operations are consumed and closed.
No new job, physical WSE action or weakened boundary is authorized by this archive.

## Where is everything?

There are two complementary storage layers in this same private repository:

1. **Git-readable layer:** `workspace/` holds all unique Markdown content and
   selected source/text/result records up to 256 KiB, plus license notices.
   Exact duplicate paths are recorded in
   [`evidence/2026-09-29/inventory/git_path_map/`](evidence/2026-09-29/inventory/git_path_map/).
   Historical source files are evidence, not automatically the recommended
   implementation. No experimental launcher is executed by this catalog.
2. **Release evidence layer:** the complete lossless snapshot covers
   **259,439 original paths / 43,142,205,800 original bytes**, excluding the
   explicit technical/private-state entries. Its 18.57 GB ZIP is split into
   individually verified assets below GitHub's per-asset limit. Every unique
   selected raw file is included; duplicate bytes have a reversible path map.
   A separate accepted-3000 evidence ZIP provides convenient focused access.

The complete [source manifest and path maps](evidence/2026-09-29/inventory/)
are sharded into manageable text files. Use `python tools/find_evidence.py
<original-path-or-substring>` to locate a source file or its canonical copy.
The [asset manifest](evidence/2026-09-29/RELEASE_ASSETS.json) records exact sizes
and SHA-256 digests. Instructions: [Evidence retrieval](EVIDENCE.md).

“Complete” means the preserved local `Cerebras 2` research workspace at the
declared snapshot, **not** the entire VM disk, unrelated projects or a complete
conversation database. Git internals, browser/credential state and reinstallable
caches are excluded explicitly. Current WaferQEq Git history is separately
preserved in a verified bundle and dated archive tags. No old branch is deleted
and no history is force-pushed.

## Reuse and safety

- This repository remains private. Uploading here does not grant redistribution
  rights for third-party SDKs or datasets; retain their included licenses.
- `.github` files under `workspace/` are inert historical snapshots. This
  catalog adds no automatic simulator/compiler/cloud workflow.
- Historical SSH/AWS/shutdown scripts must not be run merely because they are
  present. Provenance IDs and paths are not fresh operational instructions.
- Secret-pattern screening has a documented bounded scope, not a guarantee
  that arbitrary historical binary payloads contain no sensitive information.
- Existing numerical acceptance, first/final-product replay and custody scopes
  are preserved; a GitHub upload is not a new scientific validation.
