# Local preparation history

The first direct test run executed 17 tests: 16 passed and one test assertion
failed. `test_dispatcher_matches_frozen_template` collected **all** `FSAI_* u16`
constants in the kernel and incorrectly included the old `FSAI_PHASES = 21`
constant in the continuation-token set.

The test was scoped to the dispatcher template, where the eleven action tokens
are declared. No candidate source was changed. An additional test now ties the
action graph to the actual four handler return-token sets and dispatcher edges.
The initial failed preparation test is retained here rather than hidden. It was
not a compiler or numerical failure; there have been zero such executions.
