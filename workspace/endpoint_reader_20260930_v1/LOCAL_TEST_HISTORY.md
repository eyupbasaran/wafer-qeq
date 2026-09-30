# Endpoint reader validation history

The first exact-byte bundle built successfully. The first reader execution
stopped with `KeyError('initial_pilot_vectors')`: the new reader had assumed
the CHO initial dynamic readback also existed for water3000. It does not.
The historical ABI27 capture only includes initial pilot status among those
fields. No scientific acceptance threshold or old source file was changed.

The next reader version checks the available water initial status and explicitly
reports that its initial charge vector was not read back. CHO still requires
the initial status, vectors and scalars. The first bundle and failed execution
are preserved. This corrects an unsupported reader assumption rather than
inventing initial water observations or weakening the frozen endpoint gates.

A documentation patch failed its exact-text context check and changed no file;
the corrected patch was applied only after a readback established that state.

The second bundle's reader successfully recomputed all seven endpoints. Its
test run passed 21 of 22 tests; the hash-corruption test failed in test setup,
before invoking the reader, because the selected file was at the temporary
directory root and `mkdir` did not allow that directory to exist. The test now
uses `exist_ok=True`. This changes no verifier rule, data, or numerical gate.
The second bundle, successful reader output, and failed test log are preserved.
Two additional checks test that accepted flags cannot override failed numerical
metrics and that even jointly relaxed comparison gates are rejected.

The third bundle passed all seven endpoint recalculations and all 24 tests.
Its ZIP was byte-verified member by member, extracted into a fresh directory,
and then the reader and all 24 tests passed again from that directory. This
checks relocation without importing old workspace helpers or the Cerebras SDK;
it is not a second independent scientific experiment.
