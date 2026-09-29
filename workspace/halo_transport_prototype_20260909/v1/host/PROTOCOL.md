# Host protocol contract

This is a correctness fixture for destination-slot tagged pairs of complete FP32 words. It contains no QEq solve or device performance result.

## Ownership and encoding

The toy contains 12 rows, three consecutive rows per owner, on a 2-by-2 rectangle. Owner ID is `x + 2*y`. Local slots 0–2 hold owned values. Each receiver appends its distinct remote columns in ascending global-column order. A column used by several local matrix rows occupies one halo slot and is sent once to that owner per epoch.

Each source groups subscriptions by destination owner, with entries ordered by source-local row. An entry is three full unsigned32-bit words: `(epoch << 16) | receiver_combined_slot`, `s` bits, and `t` bits. The payload does not convert through FP16. Groups hold at most three entries, so the tiny prototype requires at most nine payload words per message. Ten directed peer groups cover 29 distinct remote scalar subscriptions per epoch; repeated SpMV uses remain local after arrival.

Epochs are 1, 2 and 3. Wraparound is outside this contract. Before an epoch begins, owned values are installed and every arrival flag is cleared. A receiver validates message length, epoch, halo-slot range, expected source owner and absence of duplicate slots before committing a complete message. Completion requires every halo slot exactly once. A sender keeps its transmit payload unchanged until explicit completion. Receivers cannot begin another epoch while the previous one remains active.

Tags provide semantic checks, not error-correcting transport. A payload bit flip or a consistent permutation of valid tags is detected by the fixture's independent expected-bit comparison, not necessarily by tag validation alone. The host transmit model makes an immutable snapshot; a device implementation must preserve the equivalent ownership/liveness rule for its actual asynchronous buffer.

## Saved fixture and device ABI

`evidence-v1/toy-fixture.json` contains the complete graph, FP32 CSR coefficients, row pointers, combined-slot indices, per-owner send groups, expected sources, three complete packet sequences and expected staged values. It also contains paired SpMV references:

- FP32: sequential CSR-column-order multiplication and addition, rounded separately.
- FP64: the exact stored FP32 coefficients and inputs promoted to FP64.

Device FP32 FMA, reassociation and denormal behavior are not qualified by these host references. The transport-only device test can return halo bits, which the host can subsequently use in these arithmetic checks.

Every `owners[].device_arrays` contains `config[1]` (halo count), `send_count[4]`, `send_local_slot[12]`, `send_destination_slot[12]`, `recv_count[4]`, `expected_source[12]`, `owned_bits[18]`, and `expected_staged_bits[72]`. Per-destination send arrays use index `3*destination + entry`. The unused send entries are 65,535; unused/owned expected-source entries are `0xffffffff`. `owned_bits` is epoch-major, local-row-major, then the s/t pair. Expected staged bits are epoch-major, combined-slot-major, then s/t; unused slots are padded with `0xdeadbeef`. Device initialization must use the same padding if all72 returned words are compared directly, or the runner must mask unused slots explicitly.

## Exact-water scope

The host audit reads the saved identity, Morton and strength-greedy three-row-per-owner NPZ subscriptions. Each archive is bound to the frozen counts JSON and its exact saved SHA256. It checks the permutation, canonical halos, destination slots, unique complete coverage, source-word correspondence and saved per-owner counts. Three full-bit payload patterns traverse every saved subscription, and all returned halo bits are compared with an independent direct gather. Input hashes are checked before and after.

This audit does not regenerate partitions or matrix counts, load the sparse water matrix, run SpMV or CG on water, or establish that the schedule is routable or fast on a device. The original source qualification is inherited through the frozen counts provenance. The tiny device schedule still needs its own compilation, resource, completion and output gates.
