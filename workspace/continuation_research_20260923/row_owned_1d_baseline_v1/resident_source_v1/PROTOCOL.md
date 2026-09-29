# 1D resident ABI4 three-product pilot: source review

This additive source adapter embeds the preserved resident ABI4 pilot in the frozen complete-row 1D operator. It prepares source and local tests only. The standalone candidate remains unchanged. A new source candidate, compile controls, compile attempt and runtime require separate review; none is performed here.

## Purpose and scope

The pilot starts once from immutable local chi[3] and B[3], with w=B, and a cold q. It computes the first Hp, forces a checkpoint after update 1, computes Hq, checks the explicit projected residual and neutrality, and—when the checkpoint rejects—restarts and computes the next Hp. A successful exercised probe stops with reason 5 after the third H completion. If the checkpoint already passes, reason 1 means the restart path was not exercised; it is not an independently accepted full solve.

The ABI4 arithmetic, P2 projections, snapshot semantics, scalar phases, tolerance constants and forced-checkpoint policy are preserved from `resident_compensated_probe_v1/source_tools/candidate-v2`. Only three pilot interface functions change: the input handoff, H-result/status validation, and cold transport-state check. All other pilot functions are byte-identical after newline normalization, including the full scalar state machine.

## Per-product lifecycle

Logical Hp and Hq both use physical mode 0. Internal H epochs are consecutive 1, 2 and 3, with at most three starts. Each start resets the per-product status, timestamps, poison and collective result buffers; the persistent `operator_lifecycle` records starts, completions, last completed epoch and cumulative errors. The complete vector is zero-filled and gathered again for each H call. The matrix remains initialized in the program; no matrix H2D is introduced.

PRECHECK validates the current epoch; READY and DONE validate 1,000 owners and their epoch sum. Pilot callbacks are dispatched before the operator's active/phase checks. Only one completed collective may launch the next collective or product. Product DONE records its epoch, clears operator activity and calls `pilot_h_done`. It never unblocks the host. Only the terminal pilot consensus callback releases the command stream.

The last product's ordinary `status`, `input_bits`, `output_bits`, gathered vector, CSR prefixes and root timestamps remain exported. The six existing pilot exports and a four-word `operator_lifecycle` export are added. The nine-word ABI4 snapshots retain first Hp, q before checkpoint P2 and raw Hq. They support the existing conditional residual/restart audit once a new 1D protocol adapter authenticates the actual native records. They do not provide a complete replay of the first update or native division/sqrt accuracy.

## Unchanged 1D product arithmetic

Every row uses the frozen increasing-column CSR order, separately rounded FP32 products, scalar Neumaier updates and one rounded s+c. All 1,000 matrix source files and both SDK-derived collective files are unchanged. The kernel and layout are the only modified source files. The pilot adds 364 declared payload bytes plus 16 lifecycle bytes, excluding pointers, descriptors, code, alignment, stack and runtime state.

The standalone 1D link result does not prove resident fit. A future compile must verify all 1,000 compute images, the unchanged initialized CSR payloads and the 1,024-byte reserve. Code growth must be measured rather than inferred from declared arrays. No native accuracy, full-solver convergence, speedup or novel compensation claim follows from these source checks.
