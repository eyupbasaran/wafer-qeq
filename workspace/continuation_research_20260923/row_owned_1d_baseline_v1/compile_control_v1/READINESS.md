# 1D baseline compile-only preparation

No remote preparation or launch has occurred. The source candidate remains frozen at manifest SHA `3f75ffd76a38a3afec74a645707a559e56523c1ccf3d204736199daa55a6ac98`.

The controller is a pinned derivation of the resident ABI4 compiler controller. It permits one compiler command, two workers, a 1,200-second compiler cap, 1,380-second runner cap, 1,440-second outer cap, 1,800-second SSH cap and 2,400-second package deadline. It includes no runtime, automatic retry, cleanup or shutdown. It uses the same pinned SDK image/helper, process custody, closed-package transport, evidence retrieval and exact receipt acknowledgement. ACK cancels any shutdown countdown and leaves the VM on.

Local path: `row_owned_1d_baseline_v1/compile_control_v1`. Fresh remote namespace: `/home/ubuntu/qeq-row-owned1d-spmv-20260923-compile-v1`. Guard job: `qeq-row-owned1d-spmv-compile-v1-20260923`.

The predecessor is exactly `resident_compensated_probe_v1/runtime_control_v1`, remote namespace `/home/ubuntu/qeq-resident-compensated-probe-20260923-runtime-v1`, job `qeq-resident-compensated-probe-runtime-v1-20260923`. Preparation requires an explicitly supplied actual receipt SHA, complete retrieval, exact ACK, resolved command custody and cancelled shutdown. A preserved/acknowledged `FAIL_PREFLIGHT`, `FAIL_RUNTIME` or `FAIL_POSTRUNTIME_CUSTODY` is admitted with its exact stage/count/exit evidence; the predecessor outcome is recorded unchanged. Scientific success is not required for this independent compile. Missing receipt, incomplete transport, unresolved process or missing/mismatched ACK blocks preparation.

Compilation uses the new complete-row parameters `nrows=3000,ncols=3000,pcols=40,prows=25,max_row_group_nnz=1310`. The memory gate requires all 1,000 stored compute images and allocated low-memory end at most 48,128 bytes. This preserves a 1,024-byte reserve; it does not prove runtime stack/spill safety.

The CSR initializer gate is a narrow derivative of the existing standard-library ELF parser. Its changed ABI is `csr_values:f32[1310]`, `csr_columns:u16[1310]`, `csr_rowptr:u32[4]`. The uint32 row offsets are checked as sixteen bytes, not eight. Every initialized array must be a unique writable allocated PROGBITS object, entirely file-backed by PT_LOAD, within SRAM, of exact extent/size, and equal to its authored byte hash. The complete three-array payload identifies exactly one authored owner. All 1,000 owners, 2,624,000 initialized elements and 7,876,000 bytes must be covered without duplicates. Physical coordinate decoding remains descriptive and does not establish runtime placement.

Twenty offline tests passed in `tests-v1`. These include synthetic ELF construction covering all 1,000 exact authored payloads, rejection of a changed coefficient, wrong object size/NOBITS, frozen derivations, one-compiler/no-runtime custody, explicit actual predecessor receipt/ACK, preserved failure admission and unresolved-custody rejection. Synthetic test images are not compiler outputs and establish no fit or performance result.

When the actual predecessor is retrieved and acknowledged, root may run:

```text
python -B .../compile_control_v1/control.py prepare --prior-receipt ACTUAL_RESIDENT_RUNTIME_SHA
python -B .../compile_control_v1/control.py review
```

Only after review, the independent authorized launch is `control.py launch`. After complete retrieval, `control.py ack-review --receipt ACTUAL_COMPILE_SHA`, followed by `control.py ack --receipt ACTUAL_COMPILE_SHA`, rechecks all returned files and acknowledges the exact operation outcome. These are handoff commands, not actions performed during this preparation.
