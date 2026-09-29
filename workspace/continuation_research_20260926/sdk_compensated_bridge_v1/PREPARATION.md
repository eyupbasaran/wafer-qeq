# Parallel compensated SDK bridge

This candidate reuses the previously tested parallel Neumaier operation tree in the current continuous q55/q48 two-H SDK bridge. It is a new source integration, not the previously qualified binary. No native validity or speed is claimed.

The only changed source relative to ordinary bridge candidate-v2 is `hypersparse_spmv/pe.csl`. The wrapper, layout, all 1,000 matrix initializers, two input triples, transpose, 14 collectives, status/history ABI and root-clock boundaries are byte-identical. Relative to the original September 12 parent, the manifest correctly lists kernel, layout and native module.

The native module retains the current ordinary implementation's runtime mode, start admission and serial-carry source unchanged. The wrapper admits exactly mode 0 and epochs 1 then 2; mode 0 now selects the parallel compensated accumulation. The serial h_mode1/canonical-Kahan path is not invoked. This avoids importing the earlier compensated candidate's compile-time mode specialization.

North/south per-row sums each gain a correction. The local directional merge compensates sN,cN,sS,cS and emits one rounded FP32 partial. Local and received horizontal partials enter a compensated owner sum. The owner correction is finalized before the native end timestamp. Packet formats and routing remain unchanged. Source operation order matches the earlier tested parallel implementation; newly emitted instruction association still requires native evidence.

Every mode-0 `init_task` calls `zero_out_flags_and_data` before activating trains. That reset clears all 120 north corrections, all 120 south corrections and all three owner corrections, alongside the existing sums and protocol flags. Completion remains after both horizontal trains. These are source-level reset/quiescence facts; they do not independently prove correct repeated native execution.

The exact gamma117 output inequality stays as a common prospective empirical acceptance criterion. The ordinary path's depth derivation is not a theorem for this compensated tree. Both QEq secondary screens remain unchanged. The close q55/q48 pair cannot independently prove epoch identity through this numerical tolerance; exact input histories, two-call state and clocks remain required.

Declared correction storage adds 972 bytes per PE: 480 north, 480 south, 12 owner. Code, stack, alignment and compiler placement can also change. Ordinary bridge's largest stored compute image ends at 45,488 bytes, leaving 2,640 bytes below the 48,128-byte reserved limit. This arithmetic is planning information, not a compiled-fit guarantee. Fresh all-1,000-image memory and initializer admission is mandatory.

The immutable matrix/transpose fault model, sampled runtime persistence limits, all output/lifecycle acceptance and one-session two-call scope are unchanged. This is an operator comparison; it is not a full-solver, hardware, numerical-equivalence or publication result.
