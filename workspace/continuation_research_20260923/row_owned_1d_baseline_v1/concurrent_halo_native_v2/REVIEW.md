# Syntax correction after the first compiler result

The first compiler failed at `pub const` in a metadata module, before linking or native execution. The new source removes exactly 72 `pub` tokens from 12 metadata modules. Accepted resident CSR modules use plain `const` exported through module member access. Kernel, layout, collective libraries, all metadata values and the initializer manifest/archive are byte-identical to v1. No successful compile or memory fit is asserted.

The complete 599-line kernel was reread. Its import/typed-array/conditional-expression/function/task syntax follows retained working CSL; routes, queue declarations and direct asynchronous DSR operations are inherited from the accepted exact-gather source. Dynamic DSD length and shift operators also occur in the pinned SDK hypersparse source. This is a source review, not a replacement for compiler validation. No additional speculative arithmetic/protocol edits are included in this correction.

The forthcoming driver will retain complete u32 wires for 16-bit D2H and decode their low 16 bits, consistent with the successful SDK drivers. Upper halves may retain the host canary; they are not additional device metadata and are not required to be zero. All normalized metadata words remain compared exactly.
