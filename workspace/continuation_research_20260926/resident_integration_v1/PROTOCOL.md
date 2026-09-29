# Resident geometric QEq source integration

This is preparation for the complete cold solve, separate from the frozen
two-H dense/sparse experiment. It is source-only and must not be launched through
the existing two-H runtime adapter. No compiler or runtime has qualified it.

The candidate retains the 3,000-row frame-997 matrix, geometric 40x25 ownership,
three rows per PE, all coefficient bits, sparse metadata, and both transport
implementations. The previous strict P2 controller supplies the recurrence,
constrained Jacobi preconditioner, period-16 explicit-residual checks, two-pass
projections, error agreements and independent terminal consensus. Every Hp and
Hq uses the current checked natural-CSL Neumaier row calculation. Ordinary Hp is
not introduced in this version.

One external start pays CSR/transport setup once. Two operator agreements cover
BOOT and SETUP. Each subsequent H pays READY and DONE; solver scalar reductions
have separate counters and callback ownership. Epochs are consecutive, bounded
at 400, and bound to logical Hp/Hq mode through the four-word operator agreement.
Only the terminal solver consensus may unblock the host. The proposed ledger
is 2+2H operator agreements, in addition to the inherited solver SUM ledger.

The global root clock starts before the cold BOOT broadcast and ends before the
terminal solver-consensus broadcast. It includes cold setup and the resident
solve, excluding the initial reduction, terminal broadcast tail and host I/O.
The old pilot clock separately excludes cold setup. Local timestamps record
setup and the last H only; they must not be treated as a complete H history.
All clocks need actual runtime validation before use.

Status40 fields 7..14 and 16..38 reset per H. Fields 0,2,6,15,39 retain the cold
start, persistent error, setup count, ABI27 and cumulative operator agreements.
Lifecycle4 is external starts, completed H calls, last completed H epoch and
persistent errors. The controller remains bounded at 200 updates, 400 H calls
and 8192 numerical/safety SUM calls. Its reason1 is only an online candidate;
cap and error exits are failures, not convergence.

Input preparation must authenticate the original chi/B arrays and reindex them
with the exact geometric permutation, prove B=w, and provide only chi/B to the
runtime. q starts at zero. No saved q48/q55 or reference endpoint is allowed.
The independent endpoint audit must retain projected residual <=1e-6, maximum
absolute charge error <=1e-6, scaled neutrality <=2^-24, the clean native
reason1 termination, and the stricter online residual <=5e-7. All terminal
vectors, counters, immutable inputs and first-Hp/last-Hq snapshots need readback.
The updated source extends snapshots from 9 to 12 words per PE, adding the actual
first p. This permits exact first-Hp replay without assuming that native scalar
division matches a host recurrence. Last-Hq replay uses the actual terminal q.
This still does not provide an independent replay of every intermediate H or
iteration. The initial 9-word source composition remains preserved as candidate-v1;
candidate-v2 is the prepared 12-word version, not a retry of any native run.

Before any native execution: review this callback bridge; construct and test a
fresh runtime grammar/independent endpoint auditor; bind cold-input provenance;
compile into fresh namespaces; inspect every compute image and its complete
CSR/metadata initialization; prove linked memory reserve; and ensure the whole
bounded run plus retrieval fits the current authorization deadline. The present
two-H operation has priority and must not be modified or overlapped.

Tests here check source invariants and an abstract epoch model. They do not
execute CSL, prove native liveness, establish compiled fit, or qualify division,
sqrt, arithmetic association or convergence. A complete one-frame solve would
be a substantive engineering milestone, not by itself a publication-ready result.
