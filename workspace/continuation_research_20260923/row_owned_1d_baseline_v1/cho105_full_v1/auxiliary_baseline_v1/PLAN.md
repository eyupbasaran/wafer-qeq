# Matched complete-CHO105 auxiliary baseline: prospective plan

No new solver case, source candidate, compiler, or simulator run has been executed for this plan. It locates the retained baseline and specifies the smallest useful host adaptation before a native port. The immediate ABI5/ABI6 queue is unchanged.

## Existing baseline

The reusable implementation is `continuation_research_20260911/reliable_auxiliary_v1/kernel.py`, SHA256 `1be1488d1fed68389222d90d21b119cafb7c074d7bf88d0ea2fb55337c099aba`. Its `run_frame` is reference-free and accepts inputs, private histories, a core-operations object, an event callback and a guard. The old driver is a 20-frame history experiment and should not be copied as the new one-case driver.

It solves `H s = -chi` and `H t = -1`, reconstructs `u=SUM(s)/SUM(t)` and `q=s-u*t`, and checks the final charge. A failed charge check triggers accurate auxiliary residuals and correction solves. This is an existing reliable auxiliary method, not stock LAMMPS unchanged and not a newly proposed algorithm.

The retained independent event auditor is `continuation_research_20260911/reliable_auxiliary_v1/review/audit.py`, SHA256 `7e8cda856d7ff6183eaf76df0f517d701a5abc1473c4c25dd4cee5e9a5ef61e0`. It replays more arithmetic than our new two-case CHO endpoint/ledger auditor, but its original H and SUM arithmetic must be adapted before using it here.

`continuation_research_20260923/auxiliary_phase_ledger_v1/result-v1/result.json` binds the prior accepted 20-frame sequence and its event accounting. Those saved costs are not a cold-CHO prediction. They include temporal histories and different arithmetic.

## One fixed host control

Freeze one case, `cho105-frame0-cold-reliable-auxiliary`, before running it. Reuse the exact CHO `fixture_tools/fixture-v1/solver-only` H32/chi/B/w and identity permutation, 7-by-5 owners with three rows each. Initialize both four-slot histories to positive zero; do not feed prior accepted charges or s/t references into the solver.

Preserve these existing auxiliary policy constants and branch order:

- Inner initial target: `sqrt(rho)/norm(b) <= 1e-6`, as implemented by the retained PCG. This preconditioned-residual formula is not a true residual certificate.
- At most 400 cumulative updates per RHS and eight refinement rounds. These bounds differ from the projected solver's 200-update bound and must be disclosed. Compare work to first accepted charge; do not compare cap counts as matched work budgets.
- Correction target: `rho <= 0.01*rho_fresh`; preserve the exact-zero, budget-exhausted and stagnation branches.
- Final charge check: two-pass projection of q and fresh gradient, online projected relative residual `5e-7`, scaled neutrality `2^-24`.
- Independent represented-H32 endpoint gates remain residual `1e-6`, maximum charge error `1e-6`, and scaled neutrality `2^-24`. Report original-H64 reference metrics separately, without redefining acceptance.
- Charge acceptance is checked before cap/round/stagnation termination. Save every rejected check and correction cost. No best-iterate selection or retries.

The source driver should use the same 110-second cooperative / 120-second external bound as the other local CHO controls. Freeze the plan, implementation hashes and sole case ID before that one case. References stay in a separate audit contract.

## Small, explicit arithmetic adaptation

Preserve the PCG recurrence and refinement policy. Derive an additive kernel with exact source replacements at these sites:

1. `kernel.py:140` (`csr`): replace the generic `H @ v` with the same full-row, forward, separately rounded FP32 product-and-naive-sum model used for CHO Hp. Include initial/correction H calls in the ledger.
2. `kernel.py:147` (`kahan`) and the charge core's checkpoint product: use the same forward full-row Neumaier model as CHO Hq. Both fresh auxiliary residuals and final charge checks need the accurate path. Rename old Kahan counters; `4*nnz` is not the Neumaier operation count.
3. `kernel.py:123` (`dot`), the two reconstruction sums at lines 254–255, and every charge-core SUM: substitute the authenticated 7-by-5 source-association helper. Its local fold is `(a0+a1)+a2`, then the actual SDK row/column order. A plain NumPy SUM is not matched.
4. Retain the original core's projection, vector arithmetic, division and square-root definitions. Add an explicit finite-normal-or-zero admission check matching the native input/product policy. No native division/sqrt equality is implied by the host result.

Reusable model: `row_owned_1d_baseline_v1/fullrow_solver_screen_v1/model.py`, SHA256 `9d7afb5a1767edc926b191d091df96dffde499dc7475bb201db6313e55ef179b`.

Reusable source SUM: `cho105_full_v1/source_tools/native_sum.py`, SHA256 `c045bd0d482ff8957d796502733ae3265bac0fdcf4bf77d616d8858d453eeae0`.

The endpoint auditor should reuse the already authenticated represented CHO reference and independently check reconstruction, final checkpoint arithmetic, exact event/operation order and all counts. Replaying the complete PCG arithmetic is possible using the retained auxiliary auditor, with the changed H/SUM primitives made explicit. If only endpoint/checkpoint/ledger replay is implemented initially, label that narrower scope.

## Baseline-strength caveats

The retained policy pays an initial H even when x is known zero, and computes terminal beta/d after the stopping quantity is available. These are documented costs, not intrinsic requirements of auxiliary PCG. A first faithful control can retain them for provenance, but any performance claim must also consider these obvious removable costs. A weaker implementation must not be presented as the strongest conventional baseline.

Cold zero histories make the old extrapolator redundant. For the first host control its fixed zero-history work can stay visible; a native cold-only baseline should directly initialize s/t to zero and disclose this simplification. Warm-start comparisons require each method's own histories and a fixed multi-frame sequence; none are authorized by this one-case plan.

The old phase ledger is valid only for its observed ACTIVE/two-refinement-round paths. New CHO events can take different branches, so derive counts from every actual event, including exact-zero/cap paths. Do not reuse the old 3,444-phase aggregate or assume two rounds.

## Native implementation cost and go/no-go

A later native baseline can reuse the frozen CHO complete-row H transport, SUM collective, scalar arithmetic primitives, final charge-check routine and timing boundary. Sequential s/t solves avoid a new multi-RHS communication protocol. The real new work is a PCG/refinement state machine, per-RHS budgets, accurate residual/reconstruction callbacks, and additional preserved s/t/base-solution state. This is a moderate source port, not a mode-bit change.

At three rows per PE, each additional FP32 vector costs 12 declared bytes. A conservative four-to-eight extra live vectors would be 48–96 declared bytes per PE, before scalar state, DSDs, compiler temporaries and code/task tables. This is a planning range, not a liveness analysis or fit guarantee. The prior linker failures make code size and task-table growth at least as important as vector storage. Only compilation can establish fit.

First run and independently audit the single matched host control after source review. If it reaches the unchanged charge gates, compare all ordinary/accurate H calls, 1/2/3-lane reduction phases, guards and setup work against both accepted CHO recurrences. Choose a native port from that evidence; no winner follows from fewer reductions alone. Even a successful small native comparison remains an implementation result until complete-system size/frame variation tests the predicted synchronization-versus-H-work tradeoff.
