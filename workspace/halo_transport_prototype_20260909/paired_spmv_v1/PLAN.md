# Tiny paired SpMV continuation

2026-09-09. Continue from the passed transport-only v1. Preserve v1 completely.

Add device CSR arithmetic on the same twelve-row, four-owner fixture, with
three rows per PE, two RHS vectors and three epochs. Keep the staged source
schedule and existing transport assertions unchanged. No concurrent-schedule
change, PCG, water3000 run, hardware, timing claim or performance campaign.

Compute and return (per epoch, row, RHS) the owned-column contribution before
traffic, the halo-column contribution after complete traffic, their FP32 sum,
and a diagnostic original-CSR-order sum. The two accumulation orders can differ
in floating-point arithmetic. Compare each against its matching independently
rounded FP32 reference and an FP64 reference with a scale-aware error bound.
Use separate multiply and add instructions; do not silently relax failed exact
checks after observing device results.

Use the exact prior toy matrix and input vectors. New H2D CSR arrays are
csr_rowptr[4], csr_slots[14], csr_value_bits[14], all u32. Padding has slot65535
and coefficient bits0. New D2H arrays local_history, remote_history,
combined_history, csr_order_history each have18 f32 elements, epoch/row/RHS
order. spmv_counts[9] is u32, epoch-major counts of local,remote,full matrix
entries processed once for the pair. Existing transfer and halo outputs remain.

Independently test the numerical fixture, transfer order, returned arrays and
error paths before launch. Use one fresh remote namespace and one bounded
top-level compile, then at most one simulator session conditional on successful
compilation and static memory checks. Preserve failure evidence, no automatic
retry or cleanup. VM address remains13.48.56.68 unless the user updates it.
