# Local source test correction

The first source test invocation ran 16 tests and failed one test setup
assertion: the multiplication chosen for a negative mutation occurs in both
the north and south compute paths, not once. Fifteen tests passed. The failed
test had not yet invoked the verifier on its mutation, so this did not expose
an accepted invalid candidate or a scientific execution failure.

The test now includes the following north correction call in its search span,
making the target unique. The candidate source and its frozen manifest did not
change. No compiler or simulator had been invoked at this point.
