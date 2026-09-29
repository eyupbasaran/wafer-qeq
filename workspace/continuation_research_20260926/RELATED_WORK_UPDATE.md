# Related-work check, 26 September 2026

This is a scope check while the first complete-operator candidate compiles. It
does not establish novelty or compare measured performance across these studies.

## ISC 2026 SpMV poster

The official [ISC poster abstract](https://isc.app.swapcard.com/widget/event/isc-high-performance-2026/planning/UGxhbm5pbmdfNDQ1NjYxMg==)
describes direct CSR input with arbitrary sparsity and no reordering. Its current
scheme performs part of the operation on the host and uses the WSE for an
embarrassingly parallel portion. The authors report host/WSE communication as
the bottleneck and identify fully device-side SpMV and Krylov iteration as future
work. This is relevant related work; the abstract alone supplies no reproducible
numerical comparison or detailed routing algorithm.

Our two-H resident experiment has a different execution boundary: the host loads
two vectors once, and the device performs both complete products. That boundary
is a factual difference, not proof of novelty. Fully resident iterative methods
already exist in other WSE work.

## Sparse GEMV simulator study

The authors' [August 2026 technical write-up](https://lab.cloud/research/sparsity-free-on-a-wafer/)
reports single-core compressed sparse GEMV experiments and multi-core scaling
tests. It explicitly limits the evidence to simulator measurements and plain
kernels. Its multi-core communication bottleneck is an interpretation of total
timing, not a separately isolated measurement. The source also reports a
per-core memory-capacity failure. These observations overlap with generic
claims about bookkeeping, communication and memory limiting sparse kernels.

Consequently, observing a sparse-to-dense crossover or a buffer-capacity wall is
insufficient by itself for our contribution. Our next evidence must distinguish
setup, complete H, accepted solve, linked storage, and comparator quality. This
web write-up is not treated as a peer-reviewed performance standard or as
hardware validation.

## Established SDK comparator

The official [hypersparse SpMV example](https://cerebras-sdk-docs-140.netlify.app/csl/code-examples/benchmark-hypersparse-spmv)
is a necessary comparator family for the eventual study. A matched row-owned
dense-versus-halo experiment isolates one mechanism; it cannot establish
superiority over a two-dimensional matrix partition or the SDK implementation.
No such superiority is asserted by the present experiment.
