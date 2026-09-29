# Full-source water matrix: paired SpMV qualification

## Question and fixed scope

Can the compact complete-row kernel execute one paired FP32 SpMV of the full
authenticated 3,000-row water matrix on 1,000 simulated PEs, with exact staged
inputs, declared numerical results, and zero protocol errors?

The matrix contains 1,259,866 stored entries. PE(x,y) owns rows
`3*(x+40*y)+{0,1,2}` on a 40-by-25 rectangle. Every source FP64 coefficient is
rounded once to FP32. The two deterministic inputs are
`s[g]=1+g/256` and `t[g]=(-1)^g*(2+((37*g)%257)/128)`.
These inputs qualify implementation arithmetic; they are not a completed
QEq solution or a time-varying chemistry trajectory.

There are 20 bit-cut phases, 236,136 directed peer batches, and 548,660 paired
halo entries. Source and sink roles are disjoint within each phase. There are
56,222 one-entry, 47,304 two-entry and 132,610 three-entry packets.
This count does not prove temporal overlap, good routing or lower cycle cost.

## Frozen implementation and offline evidence

Device sources are byte-for-byte copies of the verified generic64 source:

- PE SHA-256 `fe6d77d21cf323e40aeb0c7df0c8c0bbffa02cf0cf91dc47cf57d86e3d9682a2`.
- Layout SHA-256 `4e9ce9ed67eb103fad7013ea09a14eb0d8de80ac117eb770b1c2635f0890d930`.
- Source matrix SHA-256 `7b1213b781b8ae0104948ae60b1c346088d5784c0260fbe31eff9a113c945236`.
- Binary manifest SHA-256 `21e83d5dc6ca68521aa9a426ab374d3a2a24cdca48aba37a109c16a1e0132a2c`.
- Array bundle SHA-256 `33b104fa435d8c75d1be2eefd0adda7bb722a86aab8e8a5d5139fa990c5c39a9`.

The binary bundle is 8,689,570 bytes. The independent audit reconstructed all
13,000 per-owner input arrays, all matrix coefficient roundings, all 24,000
numerical reference values, and all 2,387,000 expected readback words from
the source matrix. Expected outputs are never uploaded to the device.

Uniform capacities are K1324, H1101, send-groups454, send-entries586 and
receive-groups454. Named input/output/scratch/transport arrays total 24,720
bytes per PE. This excludes executable code, descriptors, scalar state,
imported library state and stack. A compiled static-section audit is required
before the conditional simulator invocation; it is not a full stack bound.

## Execution gate

First require the separate same-binary 64-PE trace-suppression control to pass.
Then run one SSH process into the fresh namespace
`/home/ubuntu/qeq-halo-water-spmv-20260910-v1`. Authenticate the exact package,
SDK image and helper. Compile once with a 600-second bound, check all 1,000
ELFs, and conditionally run one simulator session with a 900-second bound.
No automatic retry or replacement of preserved files is allowed.
The host driver flushes stage receipts around blocking SDK calls to stderr.
If the operation times out, the last receipt identifies the pending host
stage. These custody timestamps are not device-cycle measurements.

Use `suppress_simfab_trace=True`. A sampled 16-MiB trace threshold triggers
owned-process-group termination; it is not a hard disk quota. Record the
post-run trace inventory on success or failure. A successful run requires no
trace files. Preserve all remote files and identities; do not transfer trace
streams, individual files over 32 MiB, or selected payload data beyond 256 MiB.
The two inventory/manifest files are added outside that payload budget.

All command bounds and packaging margins must fit before 05:00 UTC on
September 10. No physical endpoint is supplied. This is simulator-only work.
The same operation records available VM memory and disk before compilation;
require at least 2 GiB available memory and 1 GiB free disk. These are launch
headroom thresholds, not a guarantee of peak usage.

## Acceptance and interpretation

Require exact readback bits for all 13 outputs, finite numerical values within
predeclared FP64 bounds, full halo and receive-group coverage, exact phase and
arithmetic counters, and zero errors. Independently recheck actual raw files
and custody manifests after retrieval. Preserve and inspect any failure.

The correctness kernel computes local-plus-remote and original-CSR products,
so it performs two diagnostic traversals. It is not a production timing
candidate. A pass would establish execution and correctness for this full
matrix. It would not establish speedup, a complete PCG solve, chemical accuracy
of a trajectory, physical-hardware performance or publication-level novelty.
