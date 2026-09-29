# Additive full-solver compile-control correction

The preserved `full_compile_v1` draft mapped its successful local test capture as
`tests-v2/result.json`, while `prepare()` requested `tests-v1/result.json`. This
would raise `KeyError` before writing the preparation contract.

This successor changes the executed qualification lookup to `tests-v2/result.json`
and assigns a fresh v2 operation schema, remote namespace and job. The candidate,
compiler arguments, initializer checks, memory reserve, process limits,
predecessor receipt and transport behavior are unchanged. Both initializer helper
files are byte-identical to v1. `changes.diff` is the complete generated change.

`tests-v1` is a preserved failed **test-harness** run: its synthetic old-source
regression case lacked the local test-capture bytes, so it failed before reaching
the intended old `KeyError`. The corrected harness supplies both synthetic capture
names. `tests-v2` passes all 11 tests. The tests execute the actual preparation
qualification prefix through every map lookup and gate, reproduce the old error,
and reject bad return codes, missing termination, failed status and recorded
failure for each qualification capture. They also check the actual acknowledged
predecessor, the unchanged bounds, and all 1,000 synthetic initializer payloads.

The derivation itself was local-only and did not prepare or launch an operation.
The parent agent separately owns operational preparation and any launch.

Pinned generated control SHA-256:
`f7da983e47a361c504816df5a8f6fe5e81c0234eb9e5e5e33c86d3db1fadac00`.
Pinned generated remote SHA-256:
`ab096c86516bf133557611ed510728e717bb7474f4e4058663e4214660d1e0f7`.

The prospective preparation command is
`python -B control.py prepare --prior-receipt e97664e914cf54fa16d130ad0e3401a274578cac61be70a9103272b1f112dacc`,
followed by `python -B control.py review`. Neither command is a retry of v1:
that draft never launched. Every prior artifact remains preserved.
