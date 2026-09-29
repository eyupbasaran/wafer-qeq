# Prospective endpoint contract recommendation

The reviewed SDK material supplies no documented correctly-rounded sqrt variant
or universal error bound. Keep the old strict-bit qualification **FAIL**. Do not
convert the observed one-step difference into an SDK-wide 1-ULP tolerance.
Evidence and precise primary references are in [SOURCES.md](</C:/Users/eyupa/Documents/Cerebras 2/continuation_research_20260912/full3000_layout_v1/numerics_review/SOURCES.md>).

## Smallest useful next contract

Proceed with full-frame structural feasibility, not a separate sqrt campaign.
Before any later scientific execution, explicitly freeze an endpoint-accuracy
contract distinct from host-bitwise/trajectory equivalence:

- Preserve the physical model, exact input identity, finite/error-free checks,
  and online thresholds: eta <= FP32(5e-7), xi <= FP32(2^-24). These alone are
  insufficient: retain every independent quality gate defined below. Do not add
  slack inferred from this result. Freeze the new implementation's arithmetic
  association, rounding and zero-denominator rules before execution.
- Native stopping is provisional. Check the actual returned q with a newly
  corresponding Hq; never pair altered q with an old Hq. The independent
  represented-system quality product below is separate from an online FP32
  Kahan product or its bitwise replay. This is future authorized work, not work
  performed here; charge all verification work separately.
- Qualify only if the complete independent endpoint gate passes. Preserve raw native
  scalars, the independent scalars, decision disagreements, errors and caps.
  A native accept with independent rejection is a failed endpoint, not permission
  for an automatic retry or retrospective tolerance change.
- Report accepted-endpoint validity separately from bitwise state matching and
  first-accepted-step equivalence. The latter requires auditing earlier candidate
  checkpoints too; a final endpoint check alone does not establish it. Measure
  the whole authorized solve/check workflow, not just the scalar tail.

This changes the *prospective qualification question*, not the old outcome.
The precise full-solver contract remains open pending implementation and a
root/user policy decision; this proposal cannot weaken the prior controls.

## Preserve the controls' complete independent quality definition

The [linear-q plan](</C:/Users/eyupa/Documents/Cerebras 2/continuation_research_20260911/linear_q_v1/PLAN.md:17>) and
[independent audit plan](</C:/Users/eyupa/Documents/Cerebras 2/continuation_research_20260911/linear_q_v1/review/AUDIT_PLAN.md:25>) require all three offline conditions jointly:

1. Represented-system true projected eta <= 1e-6.
2. Maximum absolute charge error <= 1e-6 e against the independently checked
   represented-system reference.
3. Scaled neutrality <= 2^-24.

Report absolute neutrality |sum(q)| <= 1e-10 e separately, including failures;
it is not part of this endpoint joint gate and cannot be claimed automatically
from scaled neutrality.

The executable definition is [true_quality](</C:/Users/eyupa/Documents/Cerebras 2/continuation_research_20260911/linear_q_v1/review/audit_trace.py:145>):
promote returned FP32 q, represented H32 and chi32 to FP64 without changing their
represented values; compute g=H32_as64 @ q64 + chi32_as64 using the sparse product;
form r=g-fsum(g)/N and c=chi32_as64-fsum(chi32_as64)/N, each projected once.
Compute numerator=sqrt(fsum(r_i*r_i)), denominator=sqrt(fsum(c_i*c_i)), and
eta_true=numerator/denominator, or numerator if the denominator is zero.
Compute charge_sum=fsum(q64), L1=fsum(abs(q64)), and xi_true=abs(charge_sum)/L1;
zero L1 gives zero only for all-zero q, otherwise infinity. Charge error is
max(abs(q64-qref)). These are FP64 numerical checks, not exact-real arithmetic
or the twice-projected online FP32 checkpoint association.

The reference passed by [audit_saved.py](</C:/Users/eyupa/Documents/Cerebras 2/continuation_research_20260911/linear_q_v1/review/audit_saved.py:217>) is saved float64 `q_kkt`, not a previous candidate charge or raw source MD charge.
[Reference validation](</C:/Users/eyupa/Documents/Cerebras 2/continuation_research_20260911/linear_q_v1/review/check_equations.py:50>) independently checks auxiliary s/t equations, reconstructed auxiliary charge,
projected stationarity, neutrality, the full KKT equation and agreement between
auxiliary/KKT charges. Retain those checks and their fixed tolerances: residual
ratios <=1e-11, each reference's absolute neutrality <=1e-10 e, and auxiliary/KKT
max disagreement <=1e-10*max(1,max(abs(q_kkt))). The reference absolute-neutrality
gate is mandatory even though the candidate's 1e-10 diagnostic is separate.

Crucially, H32 is the once-rounded representation of the original source H64,
verified by [represented_inputs](</C:/Users/eyupa/Documents/Cerebras 2/continuation_research_20260911/linear_q_v1/review/check_equations.py:21>).
Promoting H32 back to FP64 does not restore H64. Reference preparation explicitly
binds [H64_charge_reference_computed=false](</C:/Users/eyupa/Documents/Cerebras 2/continuation_research_20260911/linear_q_v1/review/audit_saved.py:114>).
Thus this common certificate validates the represented H32/chi32 system, not
charge error relative to an original-H64 solution, physical/force accuracy,
positive definiteness, or a rigorous forward-error bound. Keep reference arrays
out of candidate/native inputs and use them only in the independently isolated
quality audit.

For twenty-frame comparisons, preserve all frames and bootstrap/evaluation
partitioning. As [sequence_summary](</C:/Users/eyupa/Documents/Cerebras 2/continuation_research_20260911/linear_q_v1/review/audit_saved.py:52>) specifies, a failed endpoint or false online acceptance invalidates dependent
continuations for sequence success; retain their attempted work rather than
substituting a later endpoint. A completed audit process is not itself a passed
scientific gate.

Source SHA-256 identities (all under `continuation_research_20260911/linear_q_v1`):

- `PLAN.md`: `493f89e1fcb37140671bfc6dc5e16e91b6189af44b7b847bfbb7aada0e372412`.
- `review/AUDIT_PLAN.md`: `e65e4a9ec24215e92bcc609a1fa001aaae2832afe8f03c5a7169a10b5732ff6b`.
- `review/audit_saved.py`: `b51845b0be6fe2b7dd5fe2ca83ff9d95dbe50411f38ee3fba176516401d379e4`.
- `review/audit_trace.py`: `4be62ce0bfef5aeb6b9c10d6c8a4b5f6dd51a8dec82d6226250086cdaacbb5cf`.
- `review/check_equations.py`: `f4d10316a8cdc27664f81f5662f540beb1281f853a89633e631f2902e696fba7`.

## Alternatives and their limits

`sqrt_f32` is documented as a typed API, not a more accurate sqrt. Substituting
`invsqrt`, reciprocal composition or `pow` has no documented exactness advantage
and changes rounding. A Newton step alone is not a proof of correct rounding.
[Official math API](https://sdk.cerebras.ai/csl/language/libraries).

Runtime f64 is not documented; comptime_float cannot process runtime inputs.
If exact RN32 sqrt is genuinely necessary, a separately proved bounded software
implementation using integer significands and explicit midpoint/tie handling is
a plausible language-level route, not a supplied or qualified SDK feature.
Integer operations and @bitcast provide building blocks; support and cost would
still require a fresh review/qualification. Exact sqrt alone also does not prove
division or the rest of a changed solver trajectory.
[Types](https://sdk.cerebras.ai/csl/language/types),
[bitcast](https://sdk.cerebras.ai/csl/language/builtins).

Comparing squared norms can avoid sqrt for a newly defined mathematical gate,
but FP32 squaring/products can overflow/underflow and the rounding boundaries
differ from the old sqrt/div sequence. It is not a drop-in exact-equivalence
remedy; it needs a prospective specification and proof, not an ad hoc patch.

No implementation, new numerical test, corpus replay or remote action was
performed for this review. No existing records were changed.
