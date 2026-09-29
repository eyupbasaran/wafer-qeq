# Current overnight state

Last updated: 2026-09-09 23:00 UTC (02:00 Istanbul, September 10).
Deadline: 2026-09-10 05:00 UTC; wrap up from 04:45 UTC.
Status: active; concurrent_v1 and generic_spmv_v1 independently verified.
Next gate: full-water SSH timed out locally after1750s at22:41UTC. Its archive
and stderr captures are both0bytes; no remote evidence was retrieved. Remote
compile/runtime/process state is UNKNOWN. Do not retry or launch SDK baseline
until one bounded read-only diagnostic resolves host/namespace/process state.
SDK baseline package and independent auditor are ready, not launched.
No performance improvement has been measured.

23:00UTC UPDATE supersedes the unknown remote-state description above:
One read-only diagnostic and one read-only bounded record recovery succeeded.
Compile357.510s exit0; memory gate remote-reports1000ELF static pass; runtime
hit900s watchdog, TERM thenKILL, receipt910.003s/-9. Sim.log reached1,406,268
cycles and explicitly stopped onSIGTERM. FirstD2H neverreturned; no numerical
readbacks. This is insufficient time, not evidence of a device deadlock.
API-return markers do not establish completion of queued H2D/entrypoint work.
Only original bootstrapPID17286 remains, sleepinganon_pipe_write at arrays.npz;
all inventoried paths are regular. Why oldSSH neverdrained is unproven. New
binary recovery tool inreview, then exact-owned-PID stop planned; nofilescleanup.
Frozen sdk_baseline_v1 is NOT launched:900s is unsupported for fullwater
upload+twofullmatrixechoes. Freshsdk_principal192_v1 nowprepared instead:
same H[:192,:192]/vectors ascustom64,8x8,r3,SDKnativecaps200/24/24,gamma34.
Independent7180coordinate/384exactreference auditPASS;19orchestrationtestsPASS.
Driver review underway. Newboundscompile180/runtime480/bootstrap750/SSH850;
file-backedstdin, keepalive, flushedmilestones,90sretrievalalarm.
Eight projectedCPUFP64 casesfinishedPASS; trueendpointcharge/stationarity
bothbetterthanpreserveddualendpoints with39.7–46.3%fewerscalarHproducts.
This is a standard constrained-CG baseline, no novelty or measuredcyclegain.
Rawtraceindependentauditpending. TIMING_GATE_DESIGN.mdcomplete; tinycommon
resident-wrapper implementation isnextafterSDK192correctness.

Latest offline updates supersede older in-progress descriptions below:
- TRAFFIC_MODEL.md is complete and independently recomputed: custom paired
  numerical-value-hop model is7.032x native including layout permutation.
  This is analytic, not measured traffic/cycles.
- exact_source_solver_screen_v1 completed36CPUFP64 cases. Block6 strength
  decreases iterations but at1e-6 auxiliary tolerance has4.9x Jacobi charge
  error. Equal auxiliary tolerances are not equal final-charge accuracy.
- Standard projected/constrained QEq CG baseline note and resident timing
  design are complete; no projected solves or timing runs launched yet.

## Latest completed result

The paired_spmv_v1 tiny device implementation passed before this overnight
session. See halo_transport_prototype_20260909/paired_spmv_v1/STATUS.md.
The first overnight operation was launched after the offline gates passed.

## Current next step

Completed concurrent_v1: deterministic bit-cut phases. Assign a directed
peer edge to twice the least differing owner-bit index plus source orientation.
Sources and sinks are disjoint in each phase; sources chain sends, sinks drain
the fixed incoming message count in any arrival order. Four tiny phases retain
the previous barrier count. Payload, matrix, numerical contract and original
thirteen readbacks remain unchanged; three added arrays record admitted roles,
completion masks, arrival payloads and inferred source owners.

Independent protocol review found no endpoint circular-wait dependency under
the specified roles. The actual tiny operation passed; this tests its traffic
pattern, not general fabric progress. Multiple senders are admitted per phase;
it does not prove temporal payload overlap or a speedup.

Five orchestration checks, fourteen schedule tests and thirteen independent
driver tests passed. Root and independent reviewer found no concrete source
blocker. All wrappers include the absolute 05:00 UTC deadline.

The operation returned PASS: compile exit0, runtime exit0, no timeout. All186
runtime checks passed, including all288 arithmetic values. Independent audit
verified all16 arrays/3,020words, all13 old arrays unchanged, all49 returned
files, all9 packaged files, and ELF static sections. Static section ends are
19,232–19,568 bytes. Actual arrivals repeated the same source ordering each
epoch; alternate-order readiness is host-tested, not observed ondevice.
Do not launch a second copy or retry this completed operation.

The compact generic-backend ABI is recorded in generic_backend_design/.
Current case:192-row principal slice of the
authenticated water3000 matrix,64PEs with3rows/PE. This is a source-matrix
implementation diagnostic, not a new physical QEq system or full solver.
Generic compact ABI, host fixture and device sources are frozen.
One epoch, one launch, one simulator session for the first192-row operation.
Sources and evidence will be under generic_spmv_v1; root owns bounded runners
and driver, architecture device/, algorithm host/, workload review/.

Generic fixture is frozen: SHA-256
f4f9190ace3a9fc47f34797eb0b522d962a180a96c13d3d36f1407a554861766,
1,650,780 bytes. CSR7,180nnz;2,887 paired halo entries;1,228 directed batches.
Capacities K180,H102,send_groups40,send_entries75,recv_groups40. Thirteen
output arrays total20,032 words, including1,536 arithmetic values. Ten host
tests and six orchestration tests passed. Independent fixture reconstruction
agrees all64 owners and1,536 exact-rational numerical references. Root and
independent reviewer read the complete generic source without finding a
concrete blocker. Eleven independent driver tests passed; package is frozen.
The generic remote operation passed. Actual named32-bit arrays total3,312B/PE before
scalars/pointers/DSDs/imported state/code/stack, not a total fit assertion.

Generic64 actual audit passed all13arrays/20,032words and all1,536 numerical
values. Static ELF ends20,512..20,944B. Compile/runtime orchestration times were
24.60s/109.28s; these are not device performance. The default simulator produced
5,214,824,504B of trace streams; all evidence was preserved. Initial local audit
expected the wrong fixture filename; checker-only correction passed in
review/actual-evidence-v1/result-corrected.json, with no remote rerun.

generic_notrace_v1 completed successfully: copied exact captured64PE
binaries and fixture into a fresh namespace, no compiler, one runtime using
documented suppress_simfab_trace=True. Require identical raw words and explicit
zero-file trace inventory. New runners terminate the owned runtime process
group if sampled trace bytes exceed16MiB (threshold, not a disk quota); bounded
retrieval preserves excluded file identities and remote bytes. Architecture
agent independently reviewed/tested this hardening:14tests passed. A found
monitoring-exception process leak was corrected and regression-tested before
package freeze. Only constructor trace keyword changed in the runtime driver.
Independent actual audit passed110returned files,91unchanged device/build
files+fixture,13rawarrays/20,032words bit-identical,18driverchecks and1,536
arithmetic values. Compile0/runtime1/exit0, no timeout or monitor error. Trace
directory absent/files0/bytes0. Selected payload6,339,225B, archive1,920,843B.
61.32s orchestration duration, not device-cycle timing.

Full-water binary fixture is complete and independently audited under
water_spmv_v1/host/evidence-v1 and review/bundle-evidence-v1. Manifest SHA
21e83d5dc6ca68521aa9a426ab374d3a2a24cdca48aba37a109c16a1e0132a2c;
arrays.npz8,689,570B, SHA33b104fa435d8c75d1be2eefd0adda7bb722a86aab8e8a5d5139fa990c5c39a9.
Exact full-source3000rows,1000PEs,r3identity,40x25,F20. All1,259,866 FP32
coefficient roundings,24,000 numerical references,13expected arrays/2,387,000
words and13,000 per-owner input arrays independently reconstructed. Named
arrays total24,720B/PE, excluding code/scalars/imports/stack. Driver negative
tests passed10independent cases in driver-evidence-v3; driver adds62flushed
host-stage receipts to diagnose any timeout without claiming device cycles.
Full-water operation now launched after no-trace and source/input gates passed.
Compile600s/runtime900s; package pin recorded below. Do not launch a second copy.

BASELINE_DECISION.md recommends qualifying SDK-derived native hypersparseSpMV,
including its different input ownership and required resident redistribution.
Algorithm agent is building a native baseline fixture using unchanged reviewed
SDK-derived source, native2D matrix blocks and exact sameH32,s,t. Workload agent
reviews prospective gamma117 numerical bound; architecture reviews shared-image
ELF resource gate. Current custom kernel includes a second diagnostic
SpMV traversal; it is not yet a fair production timing candidate.

SDK native full-water bundle is now frozen and independently audited:
manifest4df33cf91273f4834964098411fffcdfcd415b27d2e0f059542274308c0d70f7,
arrays165f7744a9caa7070a1bd985b3c4cb632e06d5de36c2d1b44646ddae8bc4a0f0,
5,807,453B. All1,259,866entries and6,000exactdyadicreferences independently
checked. Gamma117 isprospective andsource-reviewed; exactFraction check is
authoritative. Native16 transfer ABI differsfromcustompacked32 ABI.
Driver11tests, orchestration19tests, ELFhelper15tests passed. Fresh
sdk_baseline_v1 package isready, notlaunchedwhilecustomwaterisactive.
Sequence s,t,s,t, oneSDKsession, fullmatrixecho before/after,4scalarproducts,
12,000outputs,31rawcaptures,50recordedtransfer/launchoperations.

First analytictrafficmodel fromarchitectureagent isunfavorable tocurrentrow
halo: about7x nativeSDK numerical-value-hop estimate afterlayoutconversion.
Finalsource-backedmodelpending; do notquoteasmeasuredwordtrafficorcycles.
PrioritizeSDKqualification andfairproductionmeasurement; do notautomatically
continueoptimizingthecustomtransport. CRITICAL_REVIEW_0125.md recordscriteria.

Algorithm agent isexecuting36fixedhostFP64 exact-source solvercontrols:
identity/Morton/strength6permutations ×block1/3/6 ×tol1e-6/1e-8 ×2realQEqRHS,
maxiter500,zero-start,true-residual/charge/referencechecks. Strength6splitr3
isexplicitlydistinguishedfromanew3-rowgrouping. No deviceinference.

## Run ledger

1. concurrent_v1 finished, one SSH process; exec session97393 is completed.
   Remote root /home/ubuntu/qeq-halo-concurrent-20260910-v1.
   Package 39,626 bytes, SHA-256
   b39512a9dfd30b8f17d7ddc0c0db8db8253f39dc93be76063fa159e8ac20ef51.
   PE dce7fc3ec84f830a6cb7ba4ddcd4cde98a4bfb1c4f503bdd1a9477dafde6ee1d.
   Captures under concurrent_v1/launch-v1; retrieved evidence will be
   concurrent_v1/device-evidence-v1. Compile/runtime exit0, no timeout.
2. generic_spmv_v1 finished; one SSH process, exec session85049 completed.
   Remote root /home/ubuntu/qeq-halo-generic-spmv-20260910-v1.
   Package210,532 bytes, SHA-256
   9a700d750b08561261ad25653593e53238d737f4c59a912044e389409b9da3a8.
   PE fe6d77d21cf323e40aeb0c7df0c8c0bbffa02cf0cf91dc47cf57d86e3d9682a2.
   Driver6b1edee1fa7159962e85ae32f88495f86ac81528294456f4a51ccffd8b4f1ca8.
   Capture generic_spmv_v1/launch-v1; returned evidence is
   generic_spmv_v1/device-evidence-v1. Compile/runtime exit0, no timeout.
   Raw SHA a6e4c44fe11705bdb70e6c135f196d094b40eae42fe71d62f3d02ee99f68f56c.
3. generic_notrace_v1 finished; exec session29256 completed, one SSH process.
   Remote /home/ubuntu/qeq-halo-generic-notrace-20260910-v1.
   Package1,886,092B/94files, SHA
   03b6644c4fdf63173d925cbf15ee23ec6e8bb569357e205986e0a472b65efa3c.
   No compiler; runtime300s bound. Do not launch another copy or retry.
4. water_spmv_v1 launched once at22:11UTC; exec session58301.
   Remote /home/ubuntu/qeq-halo-water-spmv-20260910-v1.
   Package8,673,479B/10files, SHA
   74b952be7216fd15ba1fc38268120850bd7d401db88985bdeae58cc3de625f70.
   Driver0cb9b8ccdfc5ed0240a2c34416461d96e934a99d8dfaefa009d58d9f418996a3.
   Compile600s, conditionalruntime900s, operation1650s, SSH1750s; no retry.
   Workload actual-audit helper ready; do not run it before fullretrievalexists.
5. sdk_baseline_v1 packaged, notlaunched. Remoteplanned
   /home/ubuntu/qeq-sdk-native-water-20260910-v1.
   Package5,845,051B/16files, SHA
   edced68caa5f71be2c6fc10fde9a4a599dac4fc7cadc663a3dc5f4dec068905e.
   Driverab201795b9ed5c28b49f41a6152a7cd560a5e812aea9efcad874fa3ffee12900.
   Runner433c3adf638b2c68df271c51c50ce577c08aa96e444ab75ae3753ce56f0b9d80.
   Launcher d29d3e3a715c9a6ec1f427d2479c8542d96f9dc664171596406553d33db79b72.
   Compile600s/runtime900s/operation1650s/SSH1750s; no retry.
   WorkloadagentpreparingactualSDKaudit; architecturefinaltrafficmodel.

## Infrastructure

- VM last user-confirmed available: ubuntu@13.48.56.68.
- Key: C:/Users/eyupa/Desktop/crbrs.pem.
- Last independently verified remote root:
  /home/ubuntu/qeq-halo-generic-spmv-20260910-v1.
- Heartbeat: qeq-overnight-experiments-until-08-00, ACTIVE, 15-minute interval.
- Local computer and Codex app must remain running for local continuation.

## Claims boundary

No measured speedup, complete PCG solve, water3000 device execution, physical
hardware measurement, or publishable contribution has yet been established.
