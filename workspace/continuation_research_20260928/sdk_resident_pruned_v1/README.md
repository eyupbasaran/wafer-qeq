# Single unreachable-branch removal from the frozen ABI28 controller

Status: local source candidate only. Twelve local source and mutation tests
passed. Compilation, memory fit, native execution and numerical correctness
have not been established for this candidate.

## Exact change

`candidate-v1/source/kernel.csl` removes one 11-line, 434-byte block from
`barrier_done`: the `wrapper_phase == Q_READY` arm that calls
`spmv_mod.begin_carry()`. All other 1,008 source files are byte-identical to the
failed ABI28 candidate. The full controller from `// QFP-BEGIN` to EOF is also
byte-identical. ABI28, exports, source initializers, ordering, arithmetic,
ownership, timing boundaries and numerical requirements are unchanged.

Manifest SHA-256:
`316811350f0bdc109ab1a5a5a204e633ff8810e80ffd20d00453cbd30990f566`

Kernel SHA-256:
`30d0fe66baeac039ee06ae3ec4f9c80faa965339223f6056b69ca35b403c2523`

The authoritative closed source inventory is the outer `manifest.json`.
`source/source-manifest.json` is inherited historical provenance, preserved
unchanged with all other source files; it is not a claim that its old output
hashes describe this new kernel.

## Reachability argument

`wrapper_phase` is one kernel-local `u32`, initially `IDLE=2`. Every source
assignment sets one named constant. The complete assigned value set is
`{0,1,2,3,5,6,7,9,10}`. No assignment sets `Q_READY=8`. No source takes the
variable's address, exports it, passes a pointer to it or mutates it through an
alias. Assignments into `wrapper_status[2]` are by-value copies, not aliases.
The symbol is absent from all other source modules. Only the intended `start`
function and observed arrays are exported; the host input contract does not
grant access to `wrapper_phase`.

This establishes that the removed arm is unreachable under normal compiled
source semantics, the frozen host call contract, and absence of memory
corruption. It is not an independent verification of compiler correctness or
arbitrary invalid host writes. Error handling outside the arm, including the
`native_q_ready` error stub and the final unexpected-phase error, is unchanged.

There remains a genuine logical checkpoint-Hq operation in the controller.
Both logical Hp and Hq use physical parallel-Neumaier mode zero. The deleted
branch was a separate legacy ordered-Kahan carry entry, and does not implement
the controller's true residual checkpoint.

## Local tests and further admission

`test_source.py` verifies the pinned manifests, exact deletion, complete closed
inventory, unchanged controller and exports, unchanged numerical manifest,
and rejects mutations that add a Q_READY assignment, address escape, external
export or arithmetic phase write. It also checks that neither a network/native
dispatch dependency nor host input/reference archive was added.

The manifest retains 200 updates, 400 H calls, checkpoint period 16, online
tolerance `5e-7` and neutrality tolerance `2^-24`. All earlier runtime and ELF
audits remain evidence about their respective earlier sources, not about this
candidate. A fresh compile would first test only whether pruning improves
memory fit; any later runtime requires fresh all-image and endpoint admission.

This is a memory-fit engineering hypothesis. It makes no speedup, successful
3,000-atom solve or publication claim. Root alone may consider or launch a
bounded compiler operation after the currently running CHO105 job is terminal.
