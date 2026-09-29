# Saved construction review: reject native implementation as-is

Read-only review of the one 9.612 s construction. No additional schedule, numerical trajectory, SDK or network operation was run. `result-v1/result.json` SHA256 is `9b848fe1a4d5fc7e67d5cc8d2306f8fdb8ca508420c6c6ef2a4d7119a8e36e75`. The prospective intent, all source/test/input identities, schedule NPZ/raw-array hashes, compact/action offsets, per-PE sums and memory proxies were independently rechecked against the saved bytes. They agree.

| Metric | One RHS | Two RHS |
|---|---:|---:|
| Exact-allgather link words | 2,997,000 | 5,994,000 |
| Proposed payload plus headers | 2,642,965 | 5,261,930 |
| Link-word reduction | 11.8130% | 12.2134% |
| Maximum proposed exchange bytes/PE | 16,697 | 24,201 |
| PEs exceeding 48,128 B in conservative baseline replacement proxy | 550 | 1,000 |

The DAG has 63,000 message events and 233,745 dependencies; it is acyclic with an abstract longest chain of 96 message events. Both chosen callback orders finish with identical compact output bits. This is not a finite-queue native liveness proof, a timing measurement or a fit certificate.

## The mapping was inherited from a different objective

The current permutation is exactly `Generator(PCG64(0)).permutation(3000)`, verified against the pinned archive `0589af575fe66a19fe30980607c9f0657cf54e952f8699d7b6a38f4e3a11c182`. It is neither RCM nor a geometry ordering. `continuation_research_20260912/full3000_operator_v1/partition_candidate_v1/{CANDIDATE.md,generate.py}` records its exploratory selection for 2D block-NNZ balance: capacity 2165 to 1380. Three-row ownership later inherited that random atom order.

This is a serious mapping confound, not evidence that sparse halos cannot help this physical matrix. Each current three-row owner needs 649–1276 vector entries (median 1105), so grouping unrelated rows already creates a broad halo. In each physical column, unions over farther consumers then saturate: mean 86.8738% of each 120-word source block; all 24,000 vertical messages are nonempty and 7,652 carry all 120 values. The unchanged 39 horizontal plus 24 vertical stages still require 63,000 messages.

The second problem is storage per transit entry. Of 2,501,965 receive-action entries, 1,459,308 are transit-only (58.33%); the median owner stores 2,772 actions. At worst PE (14,14), 5,752 B action metadata and 2,552 B compact global IDs outweigh much of the saving from reducing the 12 KB replicated vector to 5,104 B. Headers cost only 24,000 words: they are not the main failure.

The SDK's hypersparse example explicitly recommends reordering for 2D block-NNZ balance; that does not optimize row-owned halo unions. Reordering/communication-volume modeling itself is established prior art, not our research contribution. [SDK hypersparse SpMV](https://cerebras-sdk-docs-130.netlify.app/csl/code-examples/benchmark-hypersparse-spmv).

## One better implementation-compatible alternative

Use locality-preserving three-row ownership plus a bitset/rank encoding of the SAME concurrent neighbor protocol. For each PE, retain 25 local-demand masks of four u32 words, 26 downstream masks (24 remote source rows plus two directions for its own source row), 26 u16 local-rank prefixes, and 50 u16 incoming/outgoing payload counts: **968 B**. For a remote source row, its incoming mask is exactly `local_demand OR downstream_demand`. Thus a separate incoming table is unnecessary.

Scan the 120 positions of each received source-row block in ascending order. Increment the packet cursor on an incoming bit, the compact index on a local-demand bit, and the forwarding cursor on a downstream bit. The local prefix gives the starting compact rank. Copy each selected word once per RHS lane. Owned-source packing uses the same masks on the physical-row buffer. This requires bounded O(N) membership work (at most 2880 remote positions, 120 local scatter positions and 240 initial directional-pack positions/PE/H), not repeated searches of compact lists or an O(N squared) rank computation. No hardware popcount/CTZ builtin is assumed. The four packet buffers, arrival-validity bitmap and separate stream-retirement rules stay.

On the EXISTING saved worst-PE census only, replacing the obsolete action/global-ID/pack/scatter/offset tables by these 968 B changes 16,697 to **8,776 B** for one RHS and 24,201 to **16,280 B** for two. This is bookkeeping on saved dimensions, not a newly constructed or compiled candidate. It changes no traffic: under the random mapping the 11.8%/12.2% communication reduction is still weak. Two-RHS full-solver storage/code remains especially unresolved. A production native trial is not warranted until a fixed mapping screen demonstrates meaningful pruning and sufficient CSR-inclusive code headroom.

## Exact geometry is available, not inferred from an old water case

Frame997 source validation `97883bd722ca02a89ab440a4f409933b0ca4963d8f7bd13c41fed5145a5166c1` binds:

- `source_vectors.npz`: `2396bc57d83458453b5bcbb19923f9f82f44c655bbc5b05ef09bd57fcd943946`.
- `source_hessian_csr.npz`: `7c86bb624513cacbbeb9a4dfff438d2a5530e6b11117218474bdd55759f43025`.
- All H64 CSR coordinates and once-rounded coefficient bits match the current H32 archive exactly.
- Sorted atom IDs 1–3000; positions are `raw_atom_values[:,3:6]`; origin zero, cubic cell 31.0430456 Angstrom, periodic in all axes, source cutoff 10 Angstrom.

Paths are under `continuation_research_20260911/temporal_source_v1/validation_v2/evidence-v1/frame-997`. Coordinates were only read/authenticated here; no alternative ordering was generated. The cutoff is a substantial fraction of the box, and a 3D periodic neighborhood embedded in a 2D mesh can still saturate downstream unions. A better ordering is a falsifiable hypothesis, not a promised gain.
