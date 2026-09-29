# Public CSL static-initialization feasibility

The proposed mechanism is an ordinary mutable CSL global initialized from a
compile-time module constant. Each PE receives a different module filename as a
layout parameter. Floating-point values are emitted as exact `u32` bit patterns
and converted with `@bitcast`; no decimal round-trip or runtime arithmetic is
needed to construct the initial values.

The two-PE prototype declares a mutable four-element `f32` array and a mutable
six-element `u16` array. The source generator creates four CSL files and the
literal-data fixture. It does not contain a QEq matrix, reference answer, or
scientific computation.

The compile-time gate requires both named arrays to contain the exact expected
bytes in allocated, writable, initialized ELF sections covered by file-backed
PT_LOAD segments. The runtime smoke first reads both arrays on both PEs before
any host upload. It then overwrites them through normal SDK memcpy and verifies
the new values. No scientific entrypoint is exported or called.

## Evidence status

Seven local synthetic/fake-runtime tests pass in `tests-v1/`. The generated CSL
sources require the real compiler and runtime smoke before this mechanism is
accepted for the pinned SDK. This document records the proposal; consult the
parent smoke result for actual compilation and runtime evidence.

## Full-matrix integration if the smoke passes

1. Decode the authenticated input-only archive and emit one data module per PE,
   containing the exact nine padded native matrix arrays.
2. Replace only the nine zero initializers with the corresponding module
   constants. Keep the communication and numerical kernels unchanged.
3. Authenticate all emitted words against the input archive; independently
   verify their object bytes in all compiled images.
4. Recheck the complete compiled memory footprint. The existing operator has
   only 832 bytes of static headroom. The smoke checks named object sizes; it
   does not prove the absence of compiler-generated constant copies at scale.
5. Use the ordinary SDK loader, preserve the same input-vector ownership and
   four-call numerical gates, and report compilation/loading separately from
   the instrumented operator interval.

This change can remove slow simulated fabric transfers used for initialization.
It is an experiment-enabling change, not a solver speedup or a publication result.
The matrix becomes part of the compiled artifact. Comparisons must use the same
initialization policy, and changing physical frames would require either a new
artifact or an explicit matrix-update path. Compilation cannot be omitted from
an end-to-end claim that requires a new matrix every frame.

## Sources

- The pinned SDK allreduce implementation already uses mutable global array
  literals initialized from compile-time expressions, for example
  `source-v1/third_party/cerebras_allreduce/pe.csl` in the parent experiment.
- [CSL syntax](https://cerebras-sdk-docs-130.netlify.app/csl/language/syntax)
  documents mutable initialized variables and typed array literals.
- [CSL modules](https://cerebras-sdk-docs-130.netlify.app/csl/language/modules)
  documents compile-time filename and parameter bindings. These public documents
  are older than the pinned SDK; the native smoke establishes current behavior.
- A documented compile-time JSON import also exists, but this prototype uses
  plain generated CSL modules to minimize mechanisms under test. No private
  simulator-memory API or ELF patching is used.
