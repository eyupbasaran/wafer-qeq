# Continuation status

10 September 2026, user-requested continuation. The latest completed gate is the
matched-state standard-compensation diagnostic and independent saved-output
audit, `vision_gate_v1/RESULT.md`. The research direction is updated in
`vision_gate_v1/RESEARCH_DIRECTION.md`. Earlier status entries below remain as
history, with the current conclusions appended at the end.

Completed exactly one CPU blocked-checkpoint trajectory and its independent
saved-trace audit. First online candidate at58updates,7checkpoints,6restarts;
all current numerical gates passed. Entire prefix through update16 and all
subsequent saved arithmetic/counters checked independently. No extra source
case, reference solve, SSH or simulator was run. All old files remain untouched.

See `blocked_checkpoint_v1/RESULT.md` for numbers and interpretation. This closes
one development-case feasibility gap; no full-solver speedup, native numerical
equivalence, chemical accuracy or publication-ready result is established.

The six evolved-snapshot choices are frozen in
`heldout_source_v1/SAMPLING_PROTOCOL.md`: three velocity seeds, steps1000/5000,
same water3000 model. These are not equilibrium-qualified samples or independent
chemical systems. The VM and pinned stock/exporter identities passed a read-only
inventory on10September. The stock-only100-step MD pilot completed exit0 in
20.59323seconds (integrated loop20.1637seconds). Its one source process ended;
all13bounded output files were retrieved in the same SSH connection.

The final saved-output audit passed in
`heldout_source_v1/review/actual-pilot-v3/result.json`. Two earlier audit failures
on Windows/Linux metadata serialization differences and their exact source
versions remain preserved; neither caused another SSH or MD run. Numerical/state
acceptance rules did not change. The pilot does not evaluate a candidate solver
or qualify a new QEq operator. See `heldout_source_v1/RESULT.md`.

Prospective successor preparation is in `heldout_r1_1000_v1/PLAN.md`, gated on
the pilot audit. It stages only the first fixed sample, R1_1000, at0.5ps because
the three complete5000-step replicas would cost about50minutes nominally.
The remaining five samples stay pending and cannot be replaced. The sole
R1_1000 source stage and its first independent audit completed successfully:
1000steps,201.000seconds source wall, exact initial-state agreement with the
accepted pilot. Its finite evolved geometry differs from the initial frame
(atom-weighted minimum-image endpoint RMS displacement1.1933Angstrom).
See `heldout_r1_1000_v1/RESULT.md` and its linked preserved evidence.

R1_1000 fresh-fix stock/exporter run0 qualification, complete independent
periodic operator reconstruction and a new represented-H32 reference plus
independent saved-equation audit are now complete. See r1_1000_qeq_v1/RESULT.md.
All628301rawpairs match, maximum coefficient difference2.414e-14. A preserved
local custody-v1 JSON-order false rejection was corrected in a separate tested
v2 verifier; no source/SSH retry or numerical threshold change occurred.

All three frozen policies on the new isolated H32 bundle have now run once and
passed full independent saved-trace audits. CSR capped at200updates and missed
the charge-error gate (1.28993e-6 e). Full-row pairwise passed at59updates
(3.29976e-7 e); blocked passed at58updates (4.13154e-7 e). Both used7checkpoints
and6restarts; blocked used633scalar reductions against643forpairwise, but more
checkpoint-tree additions. All endpoints fail the older1e-10 e absolute
neutrality threshold while satisfying the current scaled-neutrality screen.
See r1_1000_policy_v1/RESULT.md for all conditions, counts, pins and limitations.

This first preselected evolved-case replication improves the evidence for
same-model generalization. It establishes no speedup, clear blocked-over-pairwise
advantage, physical accuracy or publication-ready novelty. Next frozen source
case is R2_1000, seed8675309. A separately planned saved-vector diagnostic with
higher-accuracy/standard compensated checkpoint controls should discriminate
estimation error and useful implementation cost before a large native port.

No source/SSH/compiler/simulator process from these operations is active. The VM
was left on. This is not an active recurring48-hour campaign. No shutdown,
cleanup, report/presentation change, or physical-hardware execution occurred.

## Latest: stronger standard control and revised research question

The one all-54-saved-charge diagnostic and independent saved-output audit passed.
Kahan Hq reduced median checkpoint-evaluation error26.2% versus full-row pairwise;
chi-seeded Kahan reduced it25.9% versus blocked, with lower error at every state.
All five higher-accuracy methods accepted the SAME two saved states. Ten states
pass the looser offline joint screen, but only two have true eta<=5e-7, explaining
the online/offline count difference without claiming eight erroneous rejections.
No new Kahan trajectory or speedup was measured. Ordinary compensation is now a
required stable control, not a candidate novelty claim.

Conventional error proxies are66x or more above online tolerance and error is
not concentrated in very few rows. Defer the speculative selective-row policy.
Next engineering preparation: uniformly compensated native192 arithmetic,
including directional local partials and final-owner accumulation on the SDK2D
transport. Full-row host Kahan is not that native contract. Then qualify a real
consecutive-frame sequence with conventional s/t prediction and compare an
anchored-increment FP32 formulation against uniformly compensated warm starts.
The increment identity and temporal reuse are established ideas; a useful paid
accuracy/cost advantage is an unproven hypothesis. Preserve the existing frozen
six-snapshot protocol and its five remaining cases; do not silently replace it
with this separately prospective sequence study.

See vision_gate_v1/RESULT.md and RESEARCH_DIRECTION.md for the outcome, primary
related work, failure criteria and exact limits. Current diagnostics used local
saved files only. No process remains active from them; no VM connection was
made this turn, and no shutdown or old report/presentation change occurred.

## Latest: native192 standard compensation implemented and tested

The next bounded engineering gate is complete. See
native192_compensated_v1/RESULT.md. One SSH, one compiler invocation and one
simulator session returned normally; all ten fixed calls passed protocol.
Independent saved-only v3 audit passed all eight matrix-vector products,
1,536 output scalars, exact stage arithmetic, coordinate/value identity,
same-mode q repetitions and clock readbacks. Audit result SHA:
d5b95534787589cf4dd50107af28c0a8fd7aac6485e9ec3cb83e515aa53cd182.

Same-binary ordinary versus standard Neumaier:58,371 versus113,574 instrumented
cycles, or1.945726x the interval. Maximum exact-Hx error fell50.3%(s),25.3%(t),
40.0%(q). These are output errors on the192-row fixture, not charge errors or
accepted full-solver improvements. Compensation is a standard control; the
extra observed cost currently prevents an attractive optimization claim.

The78 recorded pre-runtime ELF images reparse unchanged; compute static end
max29,328B, all-image max35,952B. Three generated auxiliaries have a separate
byte/header inventory, not a loader or dynamic-memory proof. Saved auditsv1/v2
failed on auxiliary ELF assumptions before arithmetic; both failures, sources
and tested corrections remain preserved. No remote retry or numerical-rule
change occurred. Successful audit child:2.671875CPU/2.744473wall seconds.

The frozen local launcher's timeout-kill branch has a late-reviewed unbounded
wait; this normal342.125second return did not exercise it. Future launcher use
requires a separately tested correction. No device operation is running from
this gate. VM remains on; no report/presentation edits, cleanup, installation,
shutdown or physical-hardware execution occurred.

Next planned decision is a short genuine consecutive-frame study, with matched
history information and fully charged accurate refreshes, before more native
solver implementation. Proposed development history997--1000 and evaluation
1001--1016 still require exact source/export/budget/initialization and measurable
go/no rules to be sealed. No sequence operation has started. The five remaining
preselected cold-start samples are preserved, not replaced. See
native192_compensated_v1/NEXT_DECISION.md. This is not an active recurring or
48hour campaign and does not establish publication-ready novelty.
