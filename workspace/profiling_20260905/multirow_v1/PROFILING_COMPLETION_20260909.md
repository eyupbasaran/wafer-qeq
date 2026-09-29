# Profiling completion checkpoint: 9 September 2026

The user requested profiling first; the separate 48-hour research push has not
started. No report/presentation version has been changed by this continuation.

## Current final status

Both fixed campaigns have completed and their evidence has been retrieved.
Macro profiling passed all gates. Matched local-SpMV profiling passed science,
raw-evidence and repeatability checks, but its cross-geometry instrumentation
gate failed: 2.465433 percentage points versus a predeclared limit of two.
Its assessment remains diagnostic-limited. Do not claim that all basic
profiling attribution gates passed, change a threshold, or automatically run
another campaign. See the final update below and each campaign's README.

## Initial checkpoint: active macro campaign

- Folder: raw_timeline_v1.
- Remote: /home/ubuntu/qeq-raw-timeline-20260909-v1 on ubuntu@13.48.56.68.
- Launched at 10:21:55 UTC, worker PID 6010. Do not redeploy.
- Package manifest SHA-256: 4354f9209c34cb56958abee5ccea7bb3376fe96b4ea59e9a3ff5c2fecc268f1f.
- Archive SHA-256: 345ec2389b702b0d1a3ce3ef3c6c4e8e7130c8d9c81391573fd065bf40fe234e.
- Four builds and first four captures passed; repeated captures are running.
- Existing launch-intent-v1.json and deploy-v1.json are preserved.
- No local retrieval or complete analysis exists at this checkpoint.

The experiment records 102 points defining 101 disjoint PE-local intervals.
It measures six solver stages, including mixed work/waiting. All fixed science
and instrumentation gates must pass before interpreting the profile.

Local postprocessing is ready: packaged analyze.py, independent
recheck_independent.py (44 self-checks passed) and plot_results.py. The chart
contract and source-grounded interpretation guide are additional local files,
outside the frozen package. Figures require complete primary and independent
validation and will be written to a fresh directory.

## Initial checkpoint: prepared final local-SpMV comparison

- Folder: spmv_profile_v2, offline preparation only at this checkpoint.
- Intended fresh remote namespace: /home/ubuntu/qeq-spmv-profile-20260909-v2.
- 107 offline checks passed; 18 qualified source/generated files are frozen.
- Package: 668 manifest-bound files, 13,099,818 archive bytes.
- Manifest SHA-256: 9898c2721fa3d4e07aa234766d32e149699d1f015502e1f837e440f7fe3b1d70.
- Archive SHA-256: b3b19a6cb5731813e1f3262cbaf937e9cb81eb789fe129a912f36a1311316ed8.
- Packaged parent/science/host-oracle checks passed for R1 and R3.
- No deployment/launch intent is present yet. Launch requires completed,
  independently checked macro results with all fixed instrumentation gates met.

Generated CSL is byte-identical to accepted spmv_profile_v1. This fresh balanced
four-build/eight-capture comparison adds R1 support to the host decoder/driver.
It measures 55 local dual-RHS SpMV calls per physical PE. It does not change
the numerical solver, collective method, dataset, stopping rule or chemistry
limits. An independent raw-number checker is being prepared outside the package.

## Practical stopping point

The deliverable is a validated whole-solver, macro-stage and local-SpMV readout
for both controls. It need not separately time every scalar/vector operation.
Unmeasured pure-network time and causal critical paths remain unclaimed. A
failed interpretation gate remains diagnostic-limited and is not relaxed or
automatically retried. Larger datasets, SDK baseline benchmarking and new solver
optimizations belong to later work, not this profiling continuation.

Do not stop the VM while either fixed campaign is active. Notify the user once
it is no longer needed; do not automatically shut it down.

## Update at approximately 11:08 UTC: macro complete, SpMV active

The macro campaign completed all eight captures. Evidence was retrieved and
verified (535 files). The unchanged primary analysis passed under Python 3.11,
and the independent raw-evidence checker passed. All five instrumentation gates
passed: ON/OFF overhead is 0.642% for R1 and 0.522% for R3; the slowdown shift
is 0.141 percentage points. See raw_timeline_v1/README.md for exact evidence
identities, measured regions and the resolved local Python 3.12 summation issue.
The two macro PNG figures have been rendered and visually inspected.

The final spmv_profile_v2 campaign was deployed successfully to the planned
fresh remote namespace. Worker PID 8878 is active. launch-intent-v1.json and
deploy-v1.json now exist; do not redeploy. All four builds passed. The first
capture is running, with no recorded failure at the 11:08 UTC read-only check.
The frozen package hashes above are unchanged. The independent raw checker is
ready with 56 self-checks and verified package pins.

Retrieve the final evidence only after the campaign completes or fails. Use
Python 3.11 for the unchanged packaged primary analyzer, then the independent
checker and the prepared plotter. No new optimization or 48-hour research
effort has started.

## Update at approximately 11:25 UTC: four SpMV captures complete

The first OFF and ON captures of both geometries completed with exit zero.
The first repeated capture (4-r1-on) is running. There is no recorded failure.
Full-campaign repeatability and cross-geometry instrumentation gates have not
yet been evaluated locally. The 17 macro and 18 SpMV qualified source/generated
files were rechecked and remain unchanged. Continue the existing campaign;
do not redeploy, retry or introduce a new experiment.

## Final update after local validation

spmv_profile_v2 completed all eight captures at approximately 11:42 UTC, with
no execution failure. Retrieval verified 536 files. Primary analysis under
Python 3.11 passed scientific/data validation, and the independent checker
confirmed both the measurements and the failed interpretation gate.

- OFF whole cycles: R1 832,521; R3 988,499, identical in both repeats.
- ON whole cycles: R1 837,246; R3 1,014,751, identical in both repeats.
- ON/OFF overhead: R1 0.567553%; R3 2.655744%.
- R3/R1 slowdown: 18.735623% OFF; 21.201057% ON.
- Differential perturbation: 2.465433 percentage points, exceeding two.
- ON local SpMV shares: R1 10.3315%; R3 28.7781% of summed PE-local duration.
  These are descriptive instrumented observations, not a qualified
  uninstrumented cross-geometry attribution.

Source-bound composition and work-distribution figures were rendered and
visually inspected. Preferred paths are spmv_profile_v2/figures-v2 and
spmv_profile_v2/figures-work-v2; both prominently state the failed gate. Earlier
figure versions and all source/evidence versions are preserved.

Archive SHA-256: 3a5a0b6cb98dbd1e6ec7a38c4b95abc402c91c414775ba9b2fe9ebc1b0d9f301.
Analysis SHA-256: 745d5d1dceb51e8aaab2bad2dad5274e950d0536707d2281d453b641b420e57e.
Independent SHA-256: 4cca741008f0f5c3f0575b68f54f0dfd8d09e1eff9c6c9c6b9df8596ae969a11.

No follow-up simulation or 48-hour research effort was started. The completed
profiling campaigns no longer require the VM; it was not automatically stopped.
Macro-stage attribution is usable with caveats. A fully qualified matched
SpMV attribution remains open; further measurement requires a reviewed design,
not a retry or a relaxed threshold.
