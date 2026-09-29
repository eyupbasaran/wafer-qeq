# Known RHS centering strengthens the auxiliary baseline

One complete CHO105 frame-0 cold case was frozen and run once locally. Only
the auxiliary s right-hand side changed to `-(chi-c)`, where c is the existing
source-ordered FP32 sum divided by105. The original chi remains in the charge
gradient and residual denominator. Original H32 and source-H64 endpoint checks
both pass. No native implementation or device speedup has been measured.

| Quantity | Original auxiliary | Centered auxiliary |
|---|---:|---:|
| Useful H products |113|97|
| Ordinary updates, s/t |51/55|48/45|
| Refinement rounds |2|1|
| Charge checks |3|2|
| Logical SUM values |258|218|
| Prospective paired H traversals |60|51|
| Prospective mathematical SUM phases |145|121|

Centering adds one paid sum, one division and105 subtractions. The observed
14.1593% reduction in useful H passes the prospective10% promotion criterion.
This is a host work-count improvement in an established baseline, not novel
mathematics or a native timing prediction. Frames outside frame0 are untested
for this change.

Independent represented-H32 endpoint: projected relative residual
2.12220448e-7, maximum charge error2.30596069e-7, scaled neutrality1.85926616e-8.
The source-H64 diagnostics also pass. The exact common-shift invariance holds
mathematically; the FP32 RHS construction is rounded, so original-problem
validation is mandatory and was retained.

The independent saved-event audit replays all97 H products, PCG/refinement/
commit arithmetic, all counters and the first accepted original-chi checkpoint.
Result SHA `a3d533dbadfce32c48925eaed8d088f9cc642301e26273825ea425fc294d9e7a`,
path `row_owned_1d_baseline_v1/cho105_full_v1/centering_screen_v1/auditv2/result-v1.json`.
Source plan SHA `dd2906813a86356cbb2aa362dfc54b6bbca5a5ce503dde28c1e2d165e3791b17`.

All97 saved H identities map to46 width-two and5 width-one traversals. The
initial group has37/35 updates and the correction group11/10. The projected
ABI6 case needs53 traversals. Therefore fewer useful products in the projected
method does not imply fewer matrix traversals against the strengthened paired
baseline. Two-lane traversals can cost more than one-lane traversals; only the
complete native accepted-solve measurement can establish a performance ranking.

Under the proposed native guard grammar, the centered saved schedule would
have121+3*51+2=276 total collective invocations, versus327 for uncentered
auxiliary and458 for the accepted projected ABI6. This is a conditional count,
not a cycle estimate. It assumes the same host trajectory survives native
division/sqrt/ordering. The current frozen ABI8 candidate is still uncentered.

Electronegativity gauge centering is already used in prior work, including
[Soft-FQEq, section2.4](https://arxiv.org/html/2604.27910v1#S2.SS4). That work
uses a different model and does not establish our Krylov speedup. This result
strengthens experimental fairness; it does not establish publishable novelty.
