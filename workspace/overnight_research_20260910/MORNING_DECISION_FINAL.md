# Morning research assessment

10 September2026,04:31UTC. No new experiment is active. This supersedes the
changing draft; all experimental evidence and earlier versions are preserved.

## Decision

Continue the project as an accuracy-qualified resident-solver investigation.
Adopt the competent SDK-derived2D SpMV baseline. Stop promoting the custom
row-halo schedule or scalar-work reductions as a demonstrated QEq speedup.
The current findings are useful research progress, but they do not constitute
a strong publishable result. A simulator-only submission remains possible in
principle; no acceptance likelihood is justified by these results.

The strongest open question is:

> Can an ownership-compatible FP32 stopping and checkpoint policy reduce the
> complete cost of an independently charge-accurate resident QEq solve against
> competent stable controls, across held-out source problems?

This is a falsifiable next question, not a declaration of novelty. Projected
CG, pairwise summation, residual replacement and2D matrix partitioning are
established. Their combination on another architecture needs a demonstrated
technical mechanism and meaningful end-to-end advantage to become a paper
contribution. See RELATED_WORK_RECHECK_0401Z.md and the report's primary refs.

## What actually improved

| Observation | What it establishes | What it does not establish |
|---|---|---|
| SDK-derived192-row SpMV:34,564 simulator cycles, versus161,770–164,859 for custom row-halo | A4.68–4.77 ratio at the same row-owned interface, including redistribution; a stronger implementation baseline | A new algorithm, isolated routing effect, full3000-atom solve or physical-chip result |
| Direct versus ordinary dual FP64 controls:34.75–36.61% fewer counted scalar H actions at matched quality | A work-count difference including fresh certificates | Comparable latency; paired dual products may share communication and differ by only1–3 rounds |
| Complete-row checkpoint FP32 case returns at58 and passes the new external numerical gate; CSR case caps at200 and fails charge error | A controlled one-frame association-dependent outcome with no reference feedback during the solve | A200/58 speedup, universal CSR failure, chemical tolerance validation or native-device convergence |
| Four-row simulator replay matches every saved product, tree node and prefix | The tested local arithmetic is implementable and independently bit-checked | Distributed checkpoint or global-reduction correctness |
| Blocked model preserves decisions at all7 saved q states | Fixed-state feasibility of one explicit40-block association | Convergence of a changed trajectory, a reliability probability or a native implementation |

The optional changed-trajectory test was deferred when its independent bounded
audit setup missed the prospective04:25 review cutoff. No actual case ran.
This is a scheduling/review deferral, not numerical evidence for or against it.

## Which supervisor questions remain open?

Ownership and communication are now explicit, with a concrete PE example,
row versus block mapping, redistribution and full component timing boundaries.
The SDK comparison has materially improved. Conventional grouping is also a
stronger control than the earlier mapping story: strength grouping improved
both saved convergence and traffic; the proposed conflict was not observed.

The central profiling criticism remains only partly answered. Historical
CHO105 whole-loop profiling is available, but the new water/native path lacks
a complete resident QEq profile. We still cannot state what fraction of its
accepted solve is SpMV, reductions, updates, preconditioning or checkpoint
maintenance. Component phases cannot be summed into a valid network fraction.

The workload is now3000 atoms on the CPU, but device timing remains a192-row
slice. One unequilibrated initial water frame does not establish scale,
trajectory robustness or general chemistry. No force/energy validation has
been performed. Standard partitioner support and stronger communication-reduced
QEq controls also remain incomplete.

## Next session: gates in order

1. **Finish the deferred one-case review and run it once.** Use the retained
   core and exact reference-free bundle, unchanged200-cap, checkpoint schedule,
   first-online-return rule and numerical gates. Finish the independent bounded
   audit wrapper and RSS/output failure-path review first. Use a fresh dated
   namespace and prospective budget; tonight's expired cutoff must not be
   silently edited. A false online candidate, cap or breakdown ends this fixed
   policy branch. An infrastructure failure is separately classified and never
   triggers an automatic retry. Preserve all partial evidence.
2. **Check the remaining arithmetic and ownership assumptions before a large
   port.** The candidate still uses SciPy CSR Krylov products and NumPy global
   FP32 sums. Native SpMV and SDK collectives use different associations.
   Qualify a small integrated-device or prospectively fixed association control
   before treating the CPU trajectory as transferable. For the full40x25
   layout, the proposed transpose permutation is not the8x8 involution:
   rank1 maps to40, which maps to601. It needs a separately progress-safe
   communication schedule and measured cost. The existing two-phase exchange
   cannot be copied unchanged. Also resolve bounded full-source input-transfer
   feasibility before another expensive full-size simulator campaign.
3. **Freeze held-out inputs before viewing solver outcomes.** A reasonable
   minimum pilot is two specified post-equilibration snapshots from each of
   three independently initialized same-model trajectories, treated as three
   sampling clusters. These inputs are not yet qualified or preregistered.
   Freeze exact seeds, timestep/frame IDs, model/source hashes, charge
   conventions, case order and all three policies before running them. Keep
   all caps, breakdowns and false candidates. Add a separately qualified size
   or species family before making corresponding generalization claims.
4. **Measure complete accepted-solve cost against competent stable controls.**
   Include redistribution, reductions, vector/preconditioner work, stability
   maintenance, and setup/amortization under equivalent ownership and true
   charge quality. Account for paired dual execution. If the simpler stable
   control succeeds at lower cost, drop the more expensive checkpoint policy.
   Do not infer latency from scalar H counts or failed-control iteration caps.

No numerical charge tolerance here has been validated as chemically adequate.
The successful FP32 charge satisfies the prespecified scaled-neutrality gate
but fails the older1e-10 absolute-charge criterion. Keep both visible. A
chemistry-facing claim needs a supervisor-reviewed force/energy or trajectory
validation protocol; do not borrow tolerances from a different charge model.

## Stop/go standard

One false held-out online acceptance defeats the declared reliability gate.
If the intervention only repairs the development frame, retain a diagnostic
finding rather than a general optimization claim. A small saved iteration gain,
reduced proxy traffic or correct implementation alone is insufficient for a
strong paper. Seek an explained, reproducible advantage in complete accepted
solves over strong controls, with all costs and adverse cases disclosed.

## Handoff

The latest report is morning_report_v3/report.pdf: three main pages plus three
appendices. It is a clear research-status update suitable for discussion with
the supervisors; it does not imply the requested new full-loop profiling is
finished. All prior documents and user versions are preserved. No report has
been sent externally. VM work is finished; remind the user to stop it if no
other task needs it. Do not shut it down automatically.
