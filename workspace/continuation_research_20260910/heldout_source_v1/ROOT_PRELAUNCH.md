# Root pilot launch review

10 September 2026. Scope: exactly one stock serial 100-step MD feasibility
pilot under SAMPLING_PROTOCOL.md. The sampling seeds and times remain frozen.
No exporter, candidate solver, compiler, simulator, or prior-evidence mutation.

Root read the complete remote/local harness and independent state/custody
validator, including the final input-whitespace and interruption-handler changes.
The readable prepared input preserves all original physics/integrator settings;
only the run length and output configuration differ. The original input bytes
are retained. Thirteen harness test groups and five independent state-test
groups passed. These are local synthetic checks, not scientific executions.

Prepared seal SHA-256:
`ebcf1798d6bff43e5f5d25d3e6e7c8ae141e58a85e38327ed89945e8ace06e5c`.

Remote script SHA-256:
`12b9dfebe8aa645c7c7ce6e9c342143b09993d776137de0ce222721702810e21`.

Launcher SHA-256:
`46dcfe0d8240b2248e0068769cdcdc23c5db9db6c50b5334fb286b7c711ba8c5`.

Payload SHA-256:
`ca5310de33b4323058f84d07a6a776c041e9cdcb449b2076908a58000ce9f617`.

Launch uses one SSH process and connection, no retry, pinned host key and stock
binary. The remote operation exclusively creates its fresh namespace, samples
disk/output guards, and bounds the owned stock child to 120 CPU / 150 wall
seconds. Local transport reserves termination time within its 190-second budget.
HUP/INT/TERM exceptions enter the owned-child termination path. A successful
transport is not by itself acceptance: root will invoke the independent saved
output audit, retaining all failures and partial evidence.

The earlier read-only inventory connection is separate and already complete;
it performed no remote writes or scientific program invocations. This launch
does not authorize any retry or a larger MD batch. A passing pilot supports only
basic source viability and cost planning, not equilibrium or solver improvement.
