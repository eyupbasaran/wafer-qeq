# Parallel checkpoint product screen

The user authorized continuation after the checkpoint diagnostic. This operation
tests one exact saved CPU charge vector (update 55) with the existing 40x25
ordinary-SpMV operator. It is an accuracy feasibility screen, not a full solve,
50x30 qualification, performance comparison, or novelty claim.

## Active operation

- Local exec session: 48495. Do not duplicate or retry this launch.
- VM: ubuntu@13.60.34.91, instance i-05427334d0e0bf830, existing crbrs.pem.
- Remote namespace: /home/ubuntu/qeq-parallel-checkpoint55-20260923-runtime-v1.
- Guard job: qeq-parallel-checkpoint55-runtime-v1-20260923.
- One fresh SDK session, one epoch-1 mode-0 call, runtime cap 1800 seconds.
- No compiler, repeated start, Kahan call, matrix H2D, cleanup, or shutdown.
- Launch command: runtime_control_v1/launch_once.py --launch-approved.
- All original builds, failed probes, presentation versions and evidence remain.

The input package has 1037 files including its manifest, 131411187 unpacked
bytes, and authenticates all 1018 original build files / 1000 compute images.
All matrix initializer words were replayed locally before package preparation.
Fourteen control tests, seventeen driver tests and forty-two numerical tests
passed before launch. Independent source review found no blocking defect.

## Frozen identities

- Compile receipt: f3d326eefeb0f9dd548ffcabf51b6a7b654cc9324f755e0c4b850c190c888f72.
- Native input manifest: 1ba5b8dda5d74f53513fdbfd36cb39bb5923b9bf1acdf9359d7b57cdb85f9bf4.
- Selected q55 words: 91f299b230956943cda304be160f6c5a0ffda9986e9d772410aa09e43147d5aa.
- Driver: 8c7521dd092780b9da296070a425a08b9bfbeb1a03512975cac95c54c9ec2630.
- Numerical audit: 6d249a375ea4e5d49df224c3c662076baf434d345e1d8cf525167a65f087add6.
- Prospective gate: a454c788f36f69af0d2d54faec87d9da6b5bdcb0072a4acbeee4a3370a790355.

The prior Sep22 trace receipt 688c62d758c50847b14482b22869a08ca479ee9abe12458826b648f19d92c432
is fully acknowledged. It provides the guard predecessor, independently of the
older compiled-build receipt used for this screen.

## Prospective interpretation

See numerics/PROSPECTIVE_GATES.md. The independent represented-system endpoint
thresholds remain residual 1e-6, maximum charge error 1e-6, neutrality 2^-24.
The host-FP64 proxy online threshold is 5e-7. The projected product-error screen
budget is also 5e-7. Neither quantity includes native residual/projection/norm
rounding or establishes a device stopping decision. Raw unprojected error is
reported separately because projection hides constant-vector errors.

Input q55 has independent residual 3.5008657895e-7, maximum charge error
2.9533967127e-7, and scaled neutrality 3.4293757407e-9. These describe the saved
CPU input, not a newly computed device solution. The reference rounded once to
FP32 has host proxy residual 3.5064271442e-7 and projected error 2.1823394049e-8;
this optimistic final-rounding illustration is not a prediction of native sums.

After retrieval: verify the receipt, acknowledge the exact guard job and cancel
its shutdown countdown, independently replay the full raw protocol/input/output
capture, then run the pinned numerical audit. Retain timeout/failure outcomes
without retry or threshold changes. Never dump bootstrap.py or the EVIDENCE
base64 line in stdout.txt; read bounded progress prefixes and small JSON records.

## Local finalization ready while the runtime is active

driver/audit_capture.py independently replays receipt-bound raw protocol and
output aliases. Its SHA is aee09a62eba475301257120f2c78c188d0aaabe76ef1ccfb613fd53c838a4b76;
fourteen adversarial offline tests passed in driver/audit-tests-v1. The three
executed driver/helper files remain unchanged. finalize.py joins local transport
reverification, the successful receipt acknowledgement, raw protocol replay and
the pinned numerical audit. Seven offline finalization tests passed. Independent
review found no blocking issue in these final checks.

After launch_once.py returns a complete retrieval, inspect its small result.json.
Use acknowledge_once.py --receipt-sha256 RECEIPT --review, then exactly one
--acknowledge-approved operation. Acknowledgement preserves runtime failures and
keeps the VM on. Run finalize.py only following successful native readback and
successful acknowledgement. It writes exclusive final-audit-v1 outputs and has
no network calls. A numerical screen rejection is a retained result, not a retry
trigger or a reason to adjust thresholds.

## Conditional next design, source review only

For the current 50x30 probe, keep semantic modes [0,1,0] and inputs [p,q,p] in
solver_math.csl:158-194. Separate the native arithmetic policy at the kernel
start_h call (source/kernel.csl:505): physical policy0 can produce both Hp and Hq
while run_config keeps the solver operation's meaning. Require zero Q_READY
events for that ordinary-only policy; unexpected carry callbacks must fail.
Restore constant ordinary specialization in pe.csl, and preserve phases20-28,
both charge/gradient projections, restart and all numerical thresholds.

Capture the raw two-word Hq per PE before adding chi. The current probe audit
assumes canonical Kahan bitwise output and is inapplicable to this candidate.
A new versioned audit must check the actual 50x30 product, replay residual and
restart from its captured Hq, and keep independent endpoint checks. This design
has not been implemented or launched and is conditional on this screen's result.

## Completed native screen: ordinary substitution not admitted

The active-operation notes above are historical. Session 48495 finished with
exit 0; runtime termination and all 1063 retrieved evidence files were verified.
Receipt 75993cbda59cefdc70069118f7308cf69ce5f9faca3560ba4952029a375b592e
was acknowledged exactly once. The acknowledgement found no live compiler,
linker, container or simulator, cancelled the shutdown countdown and left the VM
on. No further remote operation is active in this task.

The independent raw protocol/custody audit passed. The numerical screen did not:
final-audit-v1/result.json reports COMPLETE_Q55_SCREEN_NOT_ACCEPTED.

| Fixed q55 quantity | Value |
| --- | ---: |
| True represented-system projected relative residual | 3.5008657895e-7 |
| Host-FP64 residual proxy using native Hq | 7.6344794483e-7 |
| Projected product error | 7.0839744349e-7 |
| Unchanged online threshold / product-error budget | 5e-7 / 5e-7 |
| Unprojected product maximum absolute error | 7.6987628796e-6 |

The native output archive SHA is
a1b19ddeb00e5c3de64563f4e09aec615fed8b9f5a47ab7a5100c7cf4fe1f977.
The host proxy rejects an input whose true residual passes the online threshold.
This is a host-proxy false-rejection risk, not an observed device stopping
decision: native residual projection, reduction and acceptance were not run.
The saved CPU input passes the independent endpoint checks; no new native
solution was generated. There is no full-solver, 50x30, speedup or novelty claim.

This outcome does not admit the conditional ordinary-only substitution above.
Do not rerun this screen, relax its thresholds, or treat operational completion
as numerical success. All previous evidence and failed attempts remain intact.

## Next local investigation

Read-only host arithmetic decomposition suggests that accumulation deserves
attention. Isolating FP32 product rounding, followed by FP64 summation and final
FP32 storage, gives q55 projected error 1.87061e-7 and proxy 3.59862e-7. A host
model with local Kahan sums and a balanced FP32 block reduction still gives
error 5.02834e-7 and proxy 5.76344e-7. These associations do not emulate native
arrival order, task interleaving or possible fused arithmetic. They localize a
plausible engineering target, not a proven native cause.

The next bounded local-only test freezes FP32 compensated accumulation at both
the block and owner-reduction stages, using q48/q54/q55 and fixed order variants.
It preserves all original thresholds and distinguishes host-model feasibility
from native qualification. No new compilation or runtime is admitted by a
local model pass alone; source/memory feasibility must also be reviewed.

## Completed local compensation feasibility test

compensation_local_v1/result-v1/result.json records one bounded local experiment
with 36 modeled products: naive, Kahan and Neumaier at both accumulation stages;
q48/q54/q55; forward/reverse within-block and ascending/descending owner orders.
All 1,259,670 matrix terms were accounted for in every model. No native source,
matrix, charge vector or threshold changed. The child completed in 5.70 seconds.

| Host model | Worst projected product error across 12 cases | q55 proxy residual |
| --- | ---: | ---: |
| Naive local and owner sums | 7.4782752318e-7 | 7.7508e-7 to 7.9831e-7 |
| Kahan local and owner sums | 3.6457195916e-7 | 4.6424e-7 to 4.6718e-7 |
| Neumaier local and owner sums | 2.6580772214e-7 | 4.1074334203e-7 |

The fixed Neumaier candidate passed all 12 screen cases. Its four modeled order
variants produced identical saved output arrays on these inputs. This is a
finite observation, not general order independence. Its worst unprojected
absolute error was 2.1571882645e-6. At q48 and q54, proxy residuals were
9.7762220002e-7 and 6.0220132490e-7, respectively: the accuracy screens passed,
but those charges remained above the online acceptance threshold. Only q55
crossed that threshold. The Kahan control also passed; the earlier failed
local-Kahan/balanced-tree illustration used a different owner reduction.

Twenty-two unit tests passed in tests-v2. tests-v1 is retained: its sole failure
was a mistaken expected Kahan result for [2^24,1,-2^24], corrected to a 2^25
fixture. The model and frozen protocol were unchanged. Both root and independent
reviewer checked arithmetic, mapping, term accounting and interpretation.

- Model SHA: a9b31fa9d2e4d6a6b78ec3c7f3da6e6f5bc9ffb1845e2a10a64616be01322612.
- Protocol SHA: 80cdeca2732a6fbfc466f995696f2c8c50ea7f71ae946ca2bbcc08d831d2326e.
- Products archive SHA: e7d3b1674e85a413f9f57e3e9dce2d6c1dc90d56755bf6f813be0f338629bbbe.

This is an improvement in explicitly chosen host arithmetic models, not yet a
native improvement. Native north/south splitting, arrival order, task scheduling
and compiler fusion are absent from the model. No full-solver or speedup claim.

## Implementation decision and remaining checks

Proceed with the smaller compensated-partial candidate first; no extra network
payload is justified by the local result. Ordinary pe.csl needs corrections for
north/south row sums, a compensated directional merge, and corrections for the
owner additions. Reset all corrections per call; apply the final owner sum plus
correction once before output export. Preserve all protocol completion checks.

Added declared data is 4*(2*R+O): 972 B/PE at 40x25 (R=120,O=3), or 808 B/PE at
50x30 (R=100,O=2), excluding code, alignment and temporaries. The retained 40x25
compile has 4512 B above the 1024-B reserve. The instrumented 50x30 compile is
already at that reserve boundary; no fit claim is justified for that geometry.

Before a full native checkpoint screen, verify the arithmetic lowering and
compiled memory footprint. Existing hq_add/hq_multiply helpers explicitly reuse
DSRs only after Q_READY/carry; they cannot simply be called during overlapping
north/south trains. Prefer a small native arithmetic check before another large
compile/runtime. Then test the new 40x25 product against the unchanged q55 gate.
Full-solver integration follows only after native accuracy passes.

No further remote action, compilation, cleanup or shutdown occurred after the
acknowledged native q55 screen. The VM was left on; this task has no active run.

## Subsequent user-authorized continuation

After the user said "go ahead", the separate one-PE arithmetic probe in
../compensated_arithmetic_probe_v1 compiled and ran successfully. Its two fixed
calls matched all expected arithmetic/reset words exactly; receipt and raw
capture custody were independently verified and acknowledged. See that
directory's SESSION.md for scope and evidence. This does not change the failed
ordinary-SpMV screen above. A new compensated distributed candidate is being
prepared locally in ../compensated_spmv_candidate_v1; it has not run natively.
