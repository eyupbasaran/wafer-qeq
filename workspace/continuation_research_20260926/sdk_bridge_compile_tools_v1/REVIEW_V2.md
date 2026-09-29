# Final independent adapter delta review

**Decision: GO for local compile preparation of the exact candidate below and
bounded compile dispatch after the stated prerequisites.** This qualifies the
adapter and candidate-schema join only; root's completed CSL source review is
separate. Do not treat it as a runtime or scientific acceptance.

- Adapter SHA-256: `3cd83400b2548631bea2bd67bf461f393e4266cb9d8ae233b1f75059c27e93de`
- Candidate: `sdk_bridge_source_v1/candidate-v2`
- Candidate manifest SHA-256: `4bb015f55c1dbc7337538d6498594f7b77fea10764870241130b9fc4e065b1a8`
- Offline test source SHA-256: `373e732deba7528356f5770ec9ff6aafd0f0ce866e950f09f11c4e1b5f5866cf`
- Adapted remote compiler SHA-256: `083767def67dbcd40042bd48a07472745417f8b95afe75c583e21d519f1f5a56`

The initial historical review in `REVIEW.md` remains preserved and superseded.
I read the changed adapter and all six offline tests. The saved bounded test
capture reports all six passing, one child, known exit zero, 0.15625 CPU seconds
and 1.1356546 wall seconds. I then independently called only authenticated
dependency loading and `validate_candidate` on the actual candidate. No
preparation, launch, collection, ACK, compiler, runtime, or network action was
invoked.

The actual read-only candidate validation passed all 1,009 source identities,
including the exact set of 1,000 matrix-owner sources. Total source bytes were
60,526,322. The assembled in-memory files contained only the source tree, candidate
manifest, and adapted remote compiler. No oracle/input archive was included by
this validation step. Helper/package construction remains the later preparation
step and retains its existing bounded closed inventory.

The source-set regression is fixed. The policy is now correctly SDK-specific:
`prevalidated-immutable-static-plan-sdk-ordinary-two-h-v1`. Both candidate and
prepared manifest validation bind the exact fault statement:

> Authenticated immutable matrix and transpose plan; arbitrary post-admission
> static-memory corruption excluded; all dynamic outputs and lifecycle require
> independent acceptance

Candidate input schema now matches its real `fixture` record exactly: 15,917
bytes, SHA-256
`b5e6a2910397064eb90695bfc6c7d7b683fa05468cb451c9df95e81421e3a880`.
This replaces the initial adapter's absent `fixture_input_sha256` candidate
field expectation. The generated remote compiler is unchanged from the three
previously reviewed substitutions, so process, guard, command bounds, parameters
and custody conclusions from the initial review remain applicable.

Before dispatch, finish and close the active sparse runtime, retrieve/audit it,
and actually acknowledge its receipt. Root must complete its wrapper-source
review and retain the exact pins above. Dispatch must pass the unmodified
whole-window reservation, strictly before 16:55 UTC. Do not shorten bounds or
use the base controller directly to bypass that reservation.

After successful compilation, static fit/custody alone is insufficient: require
new all-owner compiled matrix and transpose-plan initializer/placement replay,
then a separately admitted runtime driver, exact numerical oracle binding,
protocol/lifecycle tests and complete terminal evidence. The SDK and row-owned
implementations share the prospective operator-quality target; they do not
share identical arithmetic, partitioning, or debug instrumentation.
