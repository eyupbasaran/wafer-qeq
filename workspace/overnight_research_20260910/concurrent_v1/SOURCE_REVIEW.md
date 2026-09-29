# Concurrent tiny paired-SpMV source review

This source changes transport admission from four single-source phases to four directed bit-cut phases. The exact 12-row numerical fixture, H2D arrays, arithmetic functions, CSR validation, three epochs, and thirteen original D2H arrays remain unchanged. The source diff was checked against `halo_transport_prototype_20260909/paired_spmv_v1/device/pe_halo.csl`.

## Frozen source identities

| File | SHA-256 |
| --- | --- |
| `device/pe_halo.csl` | `dce7fc3ec84f830a6cb7ba4ddcd4cde98a4bfb1c4f503bdd1a9477dafde6ee1d` |
| `device/layout_halo.csl` | `bae7247b646ee504787e66c8f82170c257e2743c3a6c6692c398215ab89eb6f8` |
| `device/third_party/cerebras_allreduce/pe.csl` | `6263e528ce2ad37e39b116d6ea348f9852cf45d19401b59602a631431c61c8fb` |
| `device/third_party/cerebras_allreduce/layout.csl` | `c8cfc8e1ac6dbdffd35fb59d8b615f007ba7988a8e8958bb9dbe44957a0af6d3` |

The imported collective implementations retain the prior byte identities. The numerical fixture remains SHA-256 `88955cfd9a9ef0f88491ccddddf06daa555c70706b42c908121b8d08348129db`. The host schedule sidecar is `host/evidence-v1/device-contract.json`, SHA-256 `0f5c7dac9b29abee9588bd199e6e84763cbe99b1c042a90b4c28823a75e2217f`.

## Protocol and progress argument

Phase 0 admits sources 0 and 2 to sinks 1 and 3. Phase 1 reverses those roles. Phase 2 admits 0 to 2, and phase 3 admits 2 to 0. Every directed subscription occurs once; no PE is both a sender and a receiver in one phase. Sources send their destination batches sequentially. Sinks drain either one or two messages in any arrival order. All four PEs initialize message passing before the initial collective barrier.

Installed SDK `recv_message` reads its header synchronously before posting asynchronous payload reception. Source/sink separation avoids a symmetric application-level header wait. The single TX or RX buffer is reused only after its own completion callback. A PE joins a collective only after its own phase's messages complete. This argument covers the authenticated fixed schedule; actual compiler allocation, router behavior and simulator completion require execution evidence.

The receive callback increments the physical-message count independently of packet acceptance. It captures each arrival, bounds-checks the first slot before source inference, checks source eligibility and duplicate-source state, validates tags and halo slots, and drains the predetermined number of physical receives after data errors. The API provides no buffer-capacity argument or returned payload length: arbitrary malformed oversized headers are outside this protocol's safety claim. The positive fixture exercises nine three-entry batches and one two-entry batch per epoch; it does not exercise a one-entry batch.

## Evidence additions and limits

The only added D2H arrays are `phase_history[72]`, `arrival_history[216]`, and `arrival_source[24]`, all `u32`. The phase trace records role, admitted send/receive masks, completed-send mask, identified-source mask and physical receive count. The arrival trace preserves two raw nine-word receive buffers per phase, including poison padding. Inferred source labels are checked payload-derived identities, not hardware-authenticated sender metadata.

No arithmetic instruction, summation order, coefficient, vector, epoch count, collective payload, or resource assignment was changed. The local contribution still runs before halo traffic; remote and original-order contributions run after the last phase. These sources do not overlap arithmetic with transport. Concurrent admission does not by itself establish temporal overlap, speedup, full-solver behavior, or scalability. Four barriers remain per epoch; a lower ideal batch depth is only a schedule property.

Root and an independent reviewer inspected the final source and reported no concrete source blocker before compilation. No remote action or compiler execution was performed by the source author. This note records prelaunch review, not an execution PASS.
