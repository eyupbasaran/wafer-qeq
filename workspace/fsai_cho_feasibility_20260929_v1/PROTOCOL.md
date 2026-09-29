# E2 preregistration: bounded CHO host transfer and static native feasibility

User approved the detailed E2 plan with "tamam başlayabilirsin".
T0=2026-09-29T19:39:54Z; latest candidate launch20:29:54Z;
new science cutoff21:19:54Z; hard phase end21:39:54Z.
This is the two-hour local phase only. No compile, simulator, SSH/VM action,
resource purchase/resize, physical WSE, automatic retry or renewed heartbeat.
The plan is fsai_cho_feasibility_plan_20260929_v1/PLAN.md, SHA256
25dda35c39bcda65c65fb33995b2a712669a3679cdf33145f424d401061c1a9c.

## Frozen population and arithmetic

CHO105 exact-v1, all16 chronological frames0..15, identity atom ordering,
original tags1..105 mapped to row indices0..104. All frames previously exposed;
this is a transfer/development screen, not independent holdout validation.
Six arms: jacobi/fixed/fresh crossed with cold/cubic;3 repetitions resetting
factor/history. Arm order rotations0/2/4. Planned288 endpoints. Bootstrap0..3,
evaluation4..15, whole16 total is primary cost scope.

Unchanged E1 FP32 core and operator, ordinary CSR Hp/Kahan Hq, FP32 SUM,
two-pass projection, period16, maxiter200, actual Hcap400; online5e-7 and
neutrality2^-24. Mutual-top31 with unchanged original-row-index ties, FP64
local construction on represented H32 promoted exactly, one cast to G32,
same coefficients for GT. Identity ordering is a deliberate new instance,
not Water geometric ordering; differences cannot be attributed only to chemistry.
Reject construction failure, nonfinite/positive-diagonal failure, local-solve
error>1e-10 or normalization error>1e-10. No shift, rescue pattern or tuning.
All first-frame factors across FSAI arms/repeats must bit-match one another.

Fixed G is built on0 perarm/perrepeat and held in that same process. Fresh G
rebuilt on each frame. All operator/GT/groups/actual w=GT(G1) setup remains paid
eachframe;2P+2 factor products per solve. No device residency claim.
Cold q=0; cubic only own online outputs, coefficients[1],[2,-1],[3,-3,1],
[4,-6,4,-1], separate FP32 multiplies and left-to-right addition. No cross-arm,
future, source charge/s/t or reference history. A failed endpoint taints later
history-dependent endpoints; online failure stops that arm/repeat sequence.

## Sources and independent reference contract

Prepare allowlisted solver-only H32/chi/B/w bundles. Reconstruct every raw
export without reading source charge/history fields; preserve periodic/self
edges. Verify raw hashes and exact archive H/chi agreement, symmetry/finiteness,
positive represented diagonal and original IDs. Native Sept28 frame0 immutable
solver-only fixture may be read to bind matching H32/B; no old q-reference yet.
Candidate receives neither raw chemistry archive nor reference files as inputs.
No OS-level reference-access tracing is claimed; isolation is source/package
review plus process/order/custody evidence.

Only after candidate terminal/index and all referenced files are durable, a
separate bounded process creates16 represented-H32 FP64 KKT references using
the reviewed Sept28 method with independent math.fsum residual checks. It may
then bind the compatible preserved frame0 reference. Source H64 and source
LAMMPS q are not acceptance substitutes. Reference residual/neutrality<=1e-11,
KKT infinity residual<=1e-10. All288 original-order endpoints must satisfy
residual<=1e-6, max charge error<=1e-6, scaled neutrality<=2^-24.

Independent audit: source/input/factor/trace custody, endpoints, own-history,
first passing checkpoint, counts, local factor certificates and transpose;
rep0 all saved factor/constrained-action replay; reps1/2 trace array identity
and separate endpoints. No full PCG/H bitwise replay, global SPD certificate,
independent full construction replay or native numerical qualification claimed.

## Bounds and measurement

Admission reserves20+4+16+10+20=70 minutes. Candidate internal1140s,
supervisor active1170 +15s owned termination +15s publication=1200s envelope.
Reference internal180/active210+15+15=240s. Audit internal900/active930+15+15=960s.
RSS2GiB,evidence4GiB,continuous free floor4GiB;>=8GiB at preparation.
One nonspawning science child; no automatic retry. Synthetic tests and reviewed
source must qualify these envelopes before real launch. Missing/partial remains
UNRESOLVED, never a reduced-coverage success. Late admission=NOT_LAUNCHED.

Disjoint method components follow E1:input_load,permutation,jacobi_inverse_setup,
factor_conversion,pattern,factor_build,operator_setup,history_predict,solve,
history_commit. Nested timings overlap and are not re-added. Evidence writing,
reference/audit and orchestration are separate. Instrumented Python host model,
not optimized CPU or device timing. All16/boot4/eval12/all repeats reported;
no best-repeat selection, no confidence interval from three repeats.

Robust host gate:all paired totals faster,slowest candidate<fastest baseline,
median reduction>=10%. Matched starts reported; practical host-GO also requires
passing against BOTH accepted Jacobi starts. An incomplete Jacobi control makes
strongest-control superiority unresolved. Amortization only within observed16;
no extrapolation/repeated-frame extension. Old E1 and old failed gates remain.

Native work is static design only:policy1 matched for both arms,width5,height7,
byte/lifetime/transport/readback table and unknown cost terms. Old memory headroom
is not fit; H counts/two-H cycles are not new full-runtime bounds. Outcome is
GO_TO_COMPILE_REVIEW / STOP / UNRESOLVED, never runtime or publication approval.
