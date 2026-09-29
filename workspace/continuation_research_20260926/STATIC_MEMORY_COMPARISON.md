# Linked operator memory: geometric 3000-row pair

Both natural-CSL operator arms compile and fit the prospective 48,128-byte
low-memory-end gate (49,152 bytes minus a 1,024-byte reserve). Exact initializer
replay covers all 1,000 compute images. This is linked static memory, not a
measurement of complete-solver memory or dynamic runtime placement.

| Natural-CSL arm | Minimum compute-image end | Maximum compute-image end | All-image maximum including SDK helpers |
|---|---:|---:|---:|
| Dense replicated vector | 34,096 B | 34,592 B | 35,952 B |
| Sparse compact vector | 36,976 B | 39,072 B | 39,072 B |

The sparse arm's peak compute footprint is 4,480 bytes larger. Its smaller
vector allocation does not translate into lower total linked memory for this
implementation and size. Code, transport buffers and metadata also consume
memory. Do not use the vector-only reduction as a total-memory saving.

The peak dense image (owner 639) has 12,592 bytes of text, 8,092 bytes of data,
12,736 bytes of BSS, 136 bytes of low data and a 1,024-byte task table. The peak
sparse image (owner 651) has 21,596 bytes of text, 10,394 bytes of data, 5,964 bytes
of BSS, 80 bytes of low data and a 1,024-byte task table. These are different
peak owners; section totals include alignment gaps and must not be described
as a same-owner causal decomposition or independent section maxima.

Compute images were selected by exact filename and SHA-256 joins with the
all-owner initializer audit, not by guessing coordinate meaning from ELF names.
The first filename component is not a PE x-coordinate. The 35,952-byte helper
maximum is consequently kept separate from the dense compute maximum.

Sources: `dense_natural_compile_v1/retrieval-v1/retrieved/memory.json`,
`sparse_natural_compile_v2/retrieval-v1/retrieved/memory.json`, and the associated
`dense-natural-elf-audit-v1/result.json` and
`sparse-natural-elf-audit-v1/result.json`. Fresh compile admissions are
`dense-natural-compile-admission-v1.json` and
`sparse-natural-compile-admission-v1.json`.

The explicit-DSR dense predecessor had a 34,576-byte maximum compute end. The
natural source variant increases that maximum by 16 bytes. Source-level removal
of explicit descriptor reloads establishes neither smaller emitted code nor a
cycle improvement; runtime evidence is required.
