# Frame-997 native 40-by-25 structural audit requirements

12 September 2026. Read-only source/metadata review; no matrix array was loaded,
no partition/matrix arithmetic was run, and no compile, simulator, VM, solver,
or reference invocation occurred. An actual structural audit remains pending
the root's new producer, frozen schema, and explicit authorization.

## Exact source custody

Use `continuation_research_20260911/warm_start_v1/inputs/evidence-v1/frame-997/solver-only`:

- Manifest: `8a329fb656488e60bde7434143c3ab0021e81db9f12610b58467d303e21dee65`.
- H32 archive: `762d698c587afed8fa16e09a7946b3fee3e844ec3c4d4936ba6bf52305bb7421`, 5,605,107 bytes.
- chi/B/w archive: `6de80db4ea3708c018a216a2f7534716c42d7979ff2ea70e4c2fe47e42c19331`, 744 bytes.

These three identities occur in the accepted warm audit's input-custody map:
audit `f1a60797f3442f1e8f49fa111c3579f420f5fab16abfb9aa8b8dc4a579cce0ee`,
outer `91ad2b729bb000fa7663109dcf1de0c18c4bd9285071afbaae7225bab5ef3f8c`.
Manifest schema is `temporal-fp32-solver-only-v1`, case `R1_997`, n=3000,
nnz=1,259,670. Its exact files closure is H32 plus solver-inputs; vector names
are chi/B/w, all FP32. No new reference or H64 file is required for structural
counting. The previous accepted audit already established the represented input.

The 9 September counter instead pins timestep-zero H64 with 1,259,866 entries.
Its row-owned CSR/halo/factor formulas are not native 2D CSC formulas. Do not
inherit its numerical counts, old maximum row length 445, or source fingerprints.
The frame-997 reference metadata reports maximum row length 448; independently
recount that only when actual structural evaluation is authorized.

## Geometry and bijections

Orientation is width=40 (x), height=25 (y), 1,000 PEs. Native blocks are
120 matrix rows by 75 matrix columns, without padding. Matrix entry `(r,c)`
belongs to `(x=floor(c/75), y=floor(r/120))`.

- Canonical row/output ownership: `r=120*y+3*x+j`, j=0,1,2.
- Native column/input ownership: `c=75*x+3*y+j`, j=0,1,2.
- For canonical source triplet `g=40*y+x`, destination native coordinate is
  `(floor(g/25), g mod 25)`. Inverse conversion uses native triplet `h=25*x+y`
  and destination row-owner coordinate `(h mod 40, floor(h/40))`.

Prove complete 3,000-word coverage, no duplicates, coordinate bounds, unchanged
lane j, and inverse composition. This is not `(y,x)` transpose. Four triplets
are fixed points `(x,y)=(0,0),(13,8),(26,16),(39,24)`; the other 996 move. These
are analytic mapping counts, not a measured communication schedule or latency.

## Required exact structural counts

For each PE separately retain Z=entry count, C=distinct occupied local columns,
and R=distinct occupied local rows. Count all canonical stored FP32 entries,
including diagonal; no half-matrix, threshold dropping, explicit-zero removal,
or reordering of the underlying represented operator. Check CSR shape, FP32,
finite coefficients, canonical sorted unique columns, pointer monotonicity and
terminal nnz against the fixed archive before accepting counts.

Independently verify:

- Sum of the 1,000 Z values equals 1,259,670; local row/column counts sum to Z.
- Each source CSR slot appears in exactly one block with unchanged value bits
  and canonical global source coordinates; rectangular blocks need not form a
  symmetric block-count matrix even though the original operator is symmetric.
- Active local-column IDs are sorted and unique in [0,75). Column lengths are
  positive; prefix starts are contiguous, begin at zero, and terminate at Z.
- Active local-row IDs are sorted and unique in [0,120). `mat_rows` stores an
  index into this active-row list, not necessarily the dense local row index.
- Every decoded entry matches its source position; no padding or inactive row
  enters the matrix. Preserve identities of padded capacities separately.
- Per-row within-block lengths (120 per PE) and per-column lengths (75 per PE)
  support the carry/product staging maxima; report zeros as well as active rows.
- Report global maxima Zmax/Cmax/Rmax with all attaining PEs, actual per-PE
  storage, uniformly allocated storage, useful entries, and allocated padding.
- Validate u16 offsets/lengths/row positions and their terminal sums before
  narrowing. Reserve sentinels explicitly. Global nnz/byte totals require wider
  arithmetic; do not cast dimensions before multiplication.

The independent audit should rebuild counts from source CSR coordinates rather
than call the new producer or the old native preprocess implementation. If a
full packed matrix is emitted, independently decode its arrays back to source
coordinate/value identities. It need not multiply the matrix by any vector.

## Memory bounds: state what is allocated

Let `a2(k)=4*ceil(2*k/4)` model separate four-byte alignment of a u16 array.
The native matrix buffers require
`4Z + a2(Z) + 3*a2(C) + a2(R)` bytes, plus three u16 count arrays (12 bytes
under that explicit alignment policy). The unaligned shorthand is
`6Z+6C+2R`, not just `6Z`. It excludes code and library state.

The original SDK SpMV bulk formula adds four sparse partial buffers
`16R+4*a2(R)`, four receive vectors plus the transmit vector `20*Lin`, and
output `4*Lout`, with Lin=Lout=3 here. Its unaligned shorthand is therefore
`6Z+6C+26R+20Lin+4Lout`, excluding even the count arrays and runtime. The later
qualified horizontal row-scratch fix adds two u16 R-arrays; Neumaier correction
arrays, diagnostic histories, and ordered-Kahan buffers are separate additions.

For a uniform source parameterization use Zmax, Cmax and Rmax in **every PE's**
allocations, even when maxima occur on different PEs. For hypothetical per-PE
specialization evaluate each PE's summed ledger and then take the maximum;
do not call this the memory of the unchanged global-capacity source.

Keep separate named entries for chi, Jacobi B, w, current charges, RHSs, all
PCG working arrays, fresh residuals, initial/correction seeds, and predictor
histories. One three-word FP32 owner vector costs 12 bytes. Two four-slot raw
s/t histories cost 96 bytes per PE. Bit equality of B and w is not an automatic
storage alias. Shared PCG/correction scratch needs an explicit backing-buffer
and asynchronous-lifetime proof; conceptual lifetime alone does not reduce a
static declaration. Add checkpoint vector/scalar/packet storage, protocol
metadata, transport buffers, masks, timestamps and persistent validation traces.

An ordered canonical Kahan generalization needs a 75-word gathered input block,
240-word exported prefix, 241-word east carry packet, and 121-word west return
packet if it retains the existing diagnostic contract. The internal carry
buffer and exported received-packet copies are distinct allocations in the
existing source. Do not count only the three owned result words or assume
diagnostic copies disappear. Reusing one east/west packet buffer requires the
existing completed-transmit lifetime proof in the new geometry.

## Concrete implementation hazards and assurance limit

Existing native Kahan-v2 hard-codes 8x8, q24/prefix48/carry49/return25 and mask255.
Height25 requires a 25-bit gather mask. Its tag expression
`(epoch<<16)|(kind<<12)|(py<<8)|sender_x` has only four nonoverlapping y bits;
py>=16 overlaps kind. A fresh nonoverlapping tag layout is required. A larger
rectangle also changes the allreduce association: the 8x8 scalar-tail test,
including its failed exact sqrt qualification, cannot qualify this geometry.

Report known data bytes and `49152 - known_data_bytes` as an **uncompiled
remaining budget** only. Code, descriptors, compiler padding/spills, task table,
memcpy and library state, routes and stack remain unknown until the actual
source and full compiled ELF are reviewed. Historical code sizes are context,
not a bound on a changed image. Do not double-count library globals already
inside future ELF totals. A negative data-only remainder is a valid rejection;
a positive remainder is not device fit, liveness, numerical qualification or
performance evidence. Frame997 capacity does not establish later-frame fit.

## Reviewed source identities

- Prior count_partitions.py: `eeeb8a64f9d05df2a1aadc71222ef130c5cf89b035005fff202b8e42c323f485`.
- Prior memory_model.py: `a37ae9ade4add83fe09d6e605440e63a0a5fc7096078f1178dbdaccda444c86f`.
- SDK preprocess.py: `2fe9790a94bbb9e710ee29fb65cc426779de474efe6d7f40b98fa6cc60b4ca79`.
- SDK memory_usage.py: `e2f74f17bff7891303148a16f8d78a23ec4bb54bf144fa41284e76903e75932d`.
- SDK enclosing kernel.csl: `4b5806efb1143b1e1f1690fc49059b3bfd31b1df6ac4eff643b53223fc5cdc99`.
- SDK enclosing layout.csl: `643635ed9466da29d8678c4c0190bd58b4a026f49feae557eb9f7f312c99ed50`.

The SDK files are under
`overnight_research_20260910/sdk_baseline_v1/source/benchmarks/spmv-hypersparse`.
The current hard-coded Kahan derivative was inspected under
`continuation_research_20260911/native_kahan_hq_v2/source/benchmarks/spmv-hypersparse/src`.
