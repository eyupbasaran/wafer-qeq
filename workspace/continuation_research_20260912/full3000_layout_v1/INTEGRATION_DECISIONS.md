# Decisions for the first full-water implementation

This is a prospective implementation specification. No full solve, compile or
remote operation is authorized by this file itself. Existing user authorization
and a reviewed bounded launch remain necessary. No old evidence is changed.

## Numerical qualification

Implement one cold frame-997 projected-Jacobi path on 40x25 PEs. Keep q=+0,
the initial paid checkpoint, 200-update cap, period-16/recursive-candidate/cap
checks, fresh-residual restarts, and native first-accept stopping. Keep native
online eta <= FP32(5e-7) and scaled neutrality <= FP32(2^-24).

Use the existing SDK-based ordinary SpMV association, with the reviewed row-TX
scratch repair, for Hp. Use the ascending-column Kahan path for checkpoint Hq.
Retain explicit separate FP32 multiply/add operations in the Kahan and solver
helpers. The ordinary train's association and lowering are part of its native
implementation; do not claim it reproduces host CSR bits. The combined module
must share resources through a mode dispatcher, not import two conflicting task
implementations. Its code is still to be written and reviewed.

Use the native SDK sqrt/division in the prospective solver. Their raw input and
output bits must be retained at checkpoints. Do not assign a universal ULP bound,
silently replace sqrt with invsqrt, or make correctness depend on a claimed
correct-rounding guarantee absent from the reviewed documentation. The earlier
strict sqrt qualification remains FAIL and is not a pass under this decision.

The successful milestone is an independently valid accepted endpoint, distinct
from host-bitwise trajectory equivalence. After termination, independently
evaluate the actual returned q with the represented H32/chi32 promoted to FP64
and the saved, equation-checked represented-system reference. Require jointly:

- projected eta_true <= 1e-6;
- maximum absolute charge error <= 1e-6 e;
- scaled neutrality <= 2^-24.

Use exactly the definitions and zero-denominator rules in
`linear_q_v1/review/audit_trace.py:true_quality`, detailed in the accompanying
`numerics_review/RECOMMENDATION.md`. Report absolute neutrality <= 1e-10 e
separately. Keep reference inputs outside the native package. These gates cover
the represented linear system, not original-H64 or physical/force accuracy.

Native acceptance followed by a failed independent gate is a failed endpoint.
Preserve all raw evidence; no automatic retry or retrospective threshold change.
Retain and audit earlier checkpoint decisions, including disagreements, but do
not claim equivalence to a host first-crossing iteration count. The actual
checkpoint q must always be paired with its newly computed Hq.

## Bounded observations, without per-checkpoint prefixes

Allocate separate checkpoint q and Hq histories, each [201,3] FP32 words per PE.
Only the committed prefix of the histories is valid. Every entry has an ordinal,
iteration, H nonce and corresponding decision event. A full Hq must complete
before the pair is committed; partial/error cases remain incomplete and cannot
be treated as a completed checkpoint.

Store one 32-word event slot on each of the 1,000 PEs. Event e belongs to physical
PE e; every PE keeps the same event counter and only the owner stores the event.
This requires no additional routing because the event fields are already global
scalars/control state. A hard global capacity guard prohibits event ID >=1000.
The event schedule is one setup event, at most401 H completions, 200 completed
updates, 201 checkpoint decisions and one terminal event: at most804 events.
Errors stop through the same terminal path. Per-phase protocol counts are paid
and checked, but do not create an unbounded event stream.

Coalesce simultaneous period, recursive-candidate and cap reasons into one
checkpoint per update. The 201-checkpoint and 804-event bounds rely on that rule.
All errors must converge on one globally synchronized terminal event. Store
globally reduced counts/error flags in the sharded ledger, never an arbitrary
owner's local observation in place of a global result.

The future 32-word event ABI must include type, ordinal, iteration, H nonce,
mode, disposition/error, cumulative paid work counters and the relevant scalar
bits. Its exact field layout and validation will be frozen with the kernel.
Do not infer complete recurrence-bit replay from this intentionally smaller
trace. No per-checkpoint 240-word prefix history, old directional history,
owner-arrival trace, or Neumaier buffers belong to this fresh implementation.
Any retained declaration must be added back to the emitted memory accounting.

The named aligned allocation proposal is 19,048 bytes per PE before these
observations, plus 4,952 bytes for observations, totaling 24,000 bytes. This
leaves 25,152 bytes of an assumed 49,152-byte low-memory budget for omitted
state and compiled overhead. `memory-v1/memory.json` enumerates the arrays.
This is an uncompiled budget, not a total-memory bound or fit certificate.
Imported SDK state, remaining scalar/bool/pointer/DSD state, code, stack, spills
and actual linker alignment still require the compiled inventory.

## Remaining work and critical checks

1. Integrate the generated rectangular ownership parameters, corrected tags,
   25-bit gather mask and 241/121-word Kahan packets into one resident module.
2. Implement the bounded event ABI and local/global error state machine. Verify
   task, queue, DSR, buffer lifetime and compiler memory accounting together.
3. Launch one bounded integrated simulator qualification only after that review.
   Check full-matrix endpoint quality and every paid checkpoint, not isolated
   scalar latency. VM access is needed at this stage, not for the local census.

The first-safe protocol pays five extra synchronization collectives per ordinary
H and six per checkpoint H, while Kahan carries across 40 sequential column
blocks. These costs could dominate. Record them explicitly; any later removal
needs a liveness-preserving change tested against the same endpoint criteria.
The design is worth implementing to test this risk. Its structural feasibility
is not a reason to expect a speedup or a publishable result in advance.
