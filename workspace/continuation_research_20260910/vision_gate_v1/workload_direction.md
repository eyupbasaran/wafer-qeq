# Research-design review: accuracy-limited, warm-started QEq

10 September 2026. Read-only source/literature review; no new numerical products,
solver runs, MD, simulator work or saved-policy outcome inspection.

## A specific question worth testing

**Can an error-aware checkpoint policy reduce the total cost of accurately solving
consecutive QEq systems after conventional temporal prediction is included?**

The candidate would use inexpensive accumulation when its rounding-error bound
can decide the stationarity test, and a reviewed more accurate accumulation when
the decision is ambiguous. Accurate residual replacement remains a separately
specified operation. This is a prospective systems/numerical question, not an
established novel algorithm. Pairwise sums, residual replacement and temporal
prediction are existing methods. An advantage must survive their competent use
in the baseline. Residual replacement has a substantial prior literature.
[Van der Vorst and Ye](https://epubs.siam.org/doi/10.1137/S1064827599353865).

The potential contribution is a measured accuracy/cost trade-off for repeated,
constrained sparse systems on a low-precision architecture. A demonstration that
one cold solve benefits from different summation order is insufficient.

## What a stopping certificate actually establishes

Let P=I−11ᵀ/N, S={v:1ᵀv=0}, E(q)=χᵀq+qᵀHq/2, and suppose q and a stationary
reference q* satisfy the same charge constraint. Set e=q−q*, r=P(Hq+χ), and
A=(PHP)|S. These identities and bounds are direct algebra:

    r=Ae;  e=A⁻¹r if A is nonsingular;
    ||e||∞ ≤ ||r||₂ / σmin(A).

A certified small residual does not certify a specified maximum charge error
without a justified inverse/spectral bound. Positive definiteness is sufficient
for a convex minimization interpretation, but nonsingularity plus a positive
singular-value lower bound suffices for the displayed forward-error bound.
An eigsh/Ritz estimate is useful diagnostic evidence, not a certified lower bound.

If A≽μI with verified μ>0, then

    E(q)−E(q*) = eᵀHe/2 = rᵀA⁻¹r/2 ≤ ||r||₂²/(2μ).

Charge non-neutrality needs its own bound; projected stationarity cannot detect
all error components outside S. Also, an H32 residual certifies the represented
problem only. For the original operator, the residual additionally contains
P[(H64−H32)q+(χ64−χ32)]. A reference solve does not by itself prove SPD.

An outward rounding bound for Hq, χ addition, projection and norm can enclose
the *true represented residual*. Such an enclosure still does not become a
charge-error certificate. Until stronger bounds exist, use the terms
“residual-verified stopping” and “independently checked charge accuracy,” with
the latter performed after termination and never fed back as an online oracle.

## Chemistry accuracy is a separate validation layer

The present charge-error and stationarity thresholds are numerical screening
criteria. They have no established universal force or MD interpretation.
LAMMPS describes QEq as electrostatic-energy minimization and documents its
charge/energy units, neutrality restriction and tolerance parameter; this is
not a guarantee that its input tolerance equals a max-charge-error bound.
[LAMMPS QEq documentation](https://docs.lammps.org/fix_qeq_reaxff.html).

At fixed geometry, the quadratic energy error above is a useful additional
observable once the appropriate source operator is used. For a coordinate R,
the fixed-charge force difference for this quadratic QEq contribution is
−(∂χ/∂R)ᵀe−q*ᵀ(∂H/∂R)e−eᵀ(∂H/∂R)e/2, so residual magnitude alone does not bound
forces. Other charge-dependent force-field terms need their own accounting.
A full force-accuracy claim requires validated same-geometry force comparisons
that hold each tested charge vector fixed and do not silently run QEq again.
Short NVT viability cannot establish long-term energy conservation; a thermostat
changes the relevant energy accounting. Dynamics/property claims require their
own controlled MD validation and sufficiently long observation windows.

This distinction is established in charge-equilibration research: iEL-SCF studies
test energy behavior and temporal auxiliary variables, while recent shadow-QEq
work explicitly targets long-term stability and observables. Their dynamics
formulations differ from our frozen linear solver, so their tolerances cannot be
transferred directly. [Leven and Head-Gordon, iEL-SCF](https://arxiv.org/abs/1905.10872),
[Kaymak et al., shadow-QEq](https://arxiv.org/abs/2503.21176).

## Minimal falsifiable experiment

1. Complete the already frozen cold-start held-out cases without retuning. The
   saved-charge counterfactual can determine whether inaccurate checkpoint
   evaluation changes decisions; it cannot establish how a new policy's later
   iterates, work or device time would change.
2. Prospectively freeze one short consecutive-frame replay sequence, with at
   least four history frames and a modest fixed evaluation window, before
   inspecting solver outcomes. Use genuine stock-MD geometries and qualified
   per-frame operators. This is a numerical sequence benchmark, not equilibrium
   evidence. Stream frames rather than retain all full traces indefinitely.
3. Compare (a) the source-compatible dual Jacobi-CG predictor baseline,
   (b) a warm-started projected solver with an accurate checkpoint every time,
   and (c) the same projected solver with the prospective bounded decision rule.
   Keep each arm's own prior computed states, all setup/replacement costs, fixed
   gates and first-return behavior. Do not seed production runs with qref.
4. Before device work, reject the proposed policy if it gives a false acceptance,
   requires accurate fallback nearly every time, cannot reduce total work after
   bound computation/replacements, or loses its advantage under temporal reuse.
   A practical go/no-go target such as ≥20% reduction in expensive checkpoint
   work must be declared a project decision threshold, not a publishability
   threshold. Report total SpMV/reduction work and failure counts as well.
5. Only a surviving policy merits exact native-association simulator tests and
   end-to-end timing including checking, communication, conversion and resets.
   CPU work counts are not device speedups. Qualify another compatible chemistry
   family and size before claiming generality; an oxide dataset is a candidate,
   not currently qualified evidence. Water replicas remain one model family.

The pinned source already extrapolates t quadratically and s cubically using
their own histories (fix_qeq_reaxff.cpp lines 666–670); it initializes those
histories to zero and updates them after solving. Merely supplying previous
atomic q values in a new run0 does not restore those auxiliary histories. The
replay must implement/capture that actual predictor contract. The current
SAMPLING_PROTOCOL explicitly covers fresh-fix cold starts at evolved geometries,
so it cannot answer the warm-start question without a separate prospective plan.

## Feasibility and verdict

The VM can generate and qualify modest real sequences; CPU replay can reject a
weak policy before expensive simulator work. Existing row-tree qualification
helps test arithmetic realizability, but complete-row and native block-partial
associations remain different. Simulator-only access supports correctness and
simulator-cycle claims, not physical Cerebras throughput or power claims.

This direction is more application-relevant than cold-start-only checkpoint
comparisons and directly addresses the professor's concern about realistic
solver context. Its novelty and performance advantage are presently unproven.
If temporal prediction makes ordinary well-implemented QEq cheap and stable,
that is decisive adverse evidence, not a reason to exclude warm starts.

Local evidence reviewed: the pinned source copy at
research_question_20260909/workload_pilot/water3000_reconstruction_v1/fix_qeq_reaxff.cpp;
continuation_research_20260910/heldout_source_v1/SAMPLING_PROTOCOL.md;
and the previously reviewed fixed R1_1000 policy plan. No new experiment is
authorized or executed by this note.
