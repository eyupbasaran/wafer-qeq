# Two matched cold full-system controls

Run exactly strict_p2 then residual_update after the complete CHO105 fixture
and both FP64 reference systems have passed. Frame0 and original atom order are
fixed, with all105 atoms. The two new cases share every input, the7x5/L3 SDK
SUM association, forward separately rounded naive Hp, full-row Neumaier Hq,
cold zero start and the unchanged5e-7 online/1e-6 offline/2^-24 neutrality
contract. Period16 and200 updates are unchanged.

The first recurrence is the exact preserved P2 core. The second is the already
reviewed Gould-Hribar-Nocedal2001 constrained-residual-update derivative: compute
y=B*r, c=SUM(y)/d, z=y-B*c and rho=SUM(original_r*z) before replacing r by r-c.
Both retain P2 charge and true-gradient checkpoint projections. All H code is
identical. The phase adapter also wraps P2; its additional method is unused
there and only scalar values/counts are recorded.

Freeze both cases before either executes. Each has110s cooperative and120s
external bounds; outputs are exclusive. A cap is retained as nonacceptance,
not infrastructure failure. An unresolved process stops further execution.
No retry, alternate frame, chosen best iterate or reference feedback is allowed.
The runner reads only solver-only archives; reference paths exist exclusively
in audit-inputs.json. Independent audit must check original-coordinate KKT
equations, endpoint gates, terminal records, all H purposes and reduction counts
for both outcomes. Numerical replay must be separately reported if performed.

Report logical SUM lanes separately from prospective co-packed phases and
actual native collectives. Native guards can add lanes/calls. Host wall time is
operational only; no simulator or physical speedup is implied. This is a small
complete-system numerical/lifecycle baseline, not a claim of new mathematics,
large-problem scaling, force accuracy or generality across chemistry.
