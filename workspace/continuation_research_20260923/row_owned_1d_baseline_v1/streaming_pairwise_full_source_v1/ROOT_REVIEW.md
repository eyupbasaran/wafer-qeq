# Parent review: lower-memory pairwise source preview

The parent read the complete deriver, model, protocol, both test files, saved test results and exact source diff on 2026-09-23. No compiler, simulator, real-matrix solve or network operation was run for this review.

Reviewed preview manifest: `aec0981a31ea5d93c4db628c24d72bd86da8e2cc40285c895453b12e94edb60c`.
Reviewed kernel: `755d26b0e7b0a4e78265d87d26bbeea35881f894f7176919822c7103f5e10cd1`.

The ten FP32 stack entries require 40 payload bytes instead of the parent's 2,048 bytes. The declared reduction is 2,008 bytes; total linked memory is unmeasured. All functions except Hq remain byte-identical. The parent's separately specified online-1e-6 policy is retained and does not alter the still-running strict-5e-7 experiment.

Each binary carry combines a stored earlier left subtree with the incoming right subtree. Explicit positive-zero padding is retained up to the next power of two. The root slot is at most 9 for 512 leaves; lower-level merges are guarded before each stack access. Every row clears all ten slots. Empty rows return the parent's positive-zero convention. Successful term and row counters are unchanged.

Seven model tests passed in 6.054 seconds, including symbolic tree equality for every length 0 through 512, cancellation-heavy FP32 cases over the same lengths, signed zeros, mixed magnitudes, separate-product rounding, repeated scratch reuse and eight pinned tiny fixtures. Six source tests passed in 0.125 seconds. These support the source association and tested arithmetic model; they do not establish native compiler lowering or all hardware behavior.

Invalid arithmetic can be detected in a different order because independent nodes are scheduled differently. Identical invalid-path counters are not claimed. Additional scalar control can outweigh the storage benefit. Retain the level-wise parent as a possible faster alternative if it fits; a streaming implementation should not be selected merely because its declared scratch is smaller.

No source-logic blocker was found. This is a standard lower-memory implementation of an existing tree, with no novelty or speed claim. Candidate freeze, compilation, actual memory measurements and native qualification remain pending.
