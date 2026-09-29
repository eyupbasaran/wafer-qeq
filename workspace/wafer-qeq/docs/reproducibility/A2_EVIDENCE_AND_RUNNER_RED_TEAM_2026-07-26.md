# A2 evidence and Linux-runner red-team status

Date: 2026-07-26

## Decision

The A2 evidence stack is a fail-closed development scaffold. It is suitable
for structural tests and development-only method work. It is **not** a trusted
execution system and cannot produce confirmatory evidence.

Every current runner receipt is structurally
`confirmatory_eligible == False`. Validation and held-out authorization remain
unavailable until an independent signed activation authority, immutable byte
resolution, and a real privileged Linux execution path exist.

## Closed red-team findings

- Caller-created activation closures and digest maps cannot authorize
  validation or held-out work.
- Synthetic activation, gate scopes, gate results, runner bindings, and
  receipts are explicitly and permanently evidence-ineligible.
- Gate scope is integrity-recomputed and requires the exact case, method,
  control, factorial, evaluator, and artifact closure.
- The factorial gate requires all eight T/P/S cells on every case; the central
  control comparison uses the strongest coherent predeclared control envelope.
- Attempt records require the exact full-scope attempt multiset, retry slots,
  run order, host/source/dependency/budget context, and evaluator receipt
  custody.
- The runner rejects existing-PID attachment, manual polling, raw
  `ActivationClosure`, caller-asserted discrete-cap termination, impossible
  budget ledgers, and over-cap fabricated snapshots.
- Final budget events and snapshots are independently replayed before receipt
  construction.
- Any positive `memory.events.local` `max` or nonfatal `oom` delta is now a
  `memory-cap-event`, never a clean success; `oom_kill` additionally requires
  SIGKILL evidence.
- The only permitted future trusted bootstrap label is
  `clone3-clone-into-cgroup-pidfd`; the weaker pre-exec attach label was
  removed.
- Direct terminal outcomes reject clean-exit/signal and related impossible
  report combinations.

Focused local verification after these repairs passed 65
activation/budget/runner tests and repository-scoped Ruff. These are in-memory
source-contract tests; they did not invoke a worker, cgroup kernel interface,
Fabric Simulator, or WSE.

## Blocking production work

1. Pin a reviewed external trust root and implement canonical signed,
   stage-specific validation and held-out activation receipts.
2. Resolve registered artifact bytes from immutable locations and bind a
   race-safe execution handoff; self-supplied digests remain insufficient.
3. Select the exact numeric budget profile from canonical registered bytes.
   A caller-computed cap digest does not prove membership in that artifact.
4. Introduce one opaque `AttemptExecutionSpec` binding case/input bytes,
   method executable and registry entry, preprocessing, budget profile,
   worker runtime/sandbox, and attempt ID.
5. Implement and audit the actual Linux `clone3(CLONE_INTO_CGROUP |
   CLONE_PIDFD)` bootstrap, pidfd wait/reap, capability removal, FD custody,
   cgroup identity, and recurring whole-tree checks.
6. Freeze filesystem, executable, IPC, network, namespace, seccomp, and
   inherited-FD confinement so cached answers and outside helpers are not
   available to a method.
7. Build a strict evidence-bundle verifier that recomputes lifecycle
   transitions, detail and terminal digests, classification, attempt context,
   accounting, and every referenced record from bytes.
8. Validate final cgroup accounting stability and memory-event semantics on
   the exact Ubuntu 24.04 kernel under privileged stress tests.
9. Only after items 1-8 pass may a new opaque production authorization and
   cap-bound accountant terminal receipt be designed to represent evidence
   eligibility.

## Claim boundary

Passing structural tests supports only the statement that the current source
fails closed against the covered forgeries. It is not a Linux-runner result,
an equal-budget scientific comparison, a held-out A2 result, simulator
performance, or physical WSE-3 evidence.
