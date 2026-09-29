# Tiny paired-bit halo source review

Status: source prepared and manually reviewed against the captured installed SDK. No compiler or simulator result is claimed by this note.

## Exact scope

The fixed fixture has 12 rows on four PEs, three owned rows per PE, owner=x+2y. It performs three epochs. Every epoch stages sources 0,1,2,3. There are ten nonempty directed peer groups per epoch, with at most three entries per group. Each entry has exactly three u32 words: epoch/combined-slot tag, full RHS-s representation, full RHS-t representation. The test therefore sends 30 bounded application messages in total.

This is a staged correctness schedule. It tests transport, buffer reuse, exact representations and interaction with a separate scalar collective. It does not implement device SpMV, PCG, overlap, a scalable halo scheduler, or performance measurement. The host may subsequently apply unchanged toy CSR rows to returned bits as an independent correctness check.

## Installed API and compiler assumptions

The installed SDK source is captured under `../compiler-inspection-v1/`:

- `001-message_passing.csl`: SHA-256 `0649e9a79ef9db00cb054cfa4c64dbadd3314f23a6f5267b9cb32d3f6dde52dd`.
- `002-internal.csl`: SHA-256 `5a5ebc066c9a1a5da907c5e50c7e3ab6b1aac435617c27a804c58e77386f13c5`.

The library requires WSE-3, exact [*]u32 pointers for these payloads, and `init()` before traffic. Fixed-length messages use 1–31 payload wavelets; length zero selects control termination and is not an empty message. The prototype uses lengths 3,6,9 only. It uses `recv_message`, whose implementation consumes the routing header synchronously and starts asynchronous payload reception; the callback follows payload completion. No raw data_task reception is used.

The captured `000-cslc` wrapper has no dedicated message-passing option. The installed library's internal init directly configures and enables bank 14. The planned compile uses the authenticated wrapper with `--arch=wse3`, `--memcpy`, `--channels=1`, width=2,height=2, fresh output, zero west/east buffers, and the reviewed 9×4 fabric / (4,1) offset. No speculative message-passing flag is added. Compiler acceptance remains a gate.

Public background references are the [versioned WSE-3 library documentation](https://cerebras-sdk-docs-130.netlify.app/csl/language/libraries_wse3) and [official SDK examples](https://github.com/Cerebras/sdk-examples). The captured installed source is authoritative for this prototype.

## Progress and liveness

1. All PEs call mp.init and enter one configuration allreduce. Traffic starts only after all four have initialized.
2. In each source phase, that source sends nonempty peer batches sequentially. It reuses TX storage only in the completed-send callback.
3. Each expected receiver posts one receive into a freshly poisoned nine-word RX buffer. PEs with zero expected entries do not receive.
4. Receivers consume and validate their batch before joining the phase allreduce. The source joins after its final send callback. Nonparticipants join immediately.
5. The source phase advances only through the allreduce completion callback. There are 12 phase collectives after the one configuration collective.
6. Each new epoch poisons all combined-vector storage and reloads the six owned payload words. Histories preserve earlier epochs.

There is no busy-wait polling. The SDK receive's synchronous header wait is used only when an authenticated reciprocal send exists in that phase. Local MP operations complete before that same PE starts its scalar allreduce; router forwarding on other PEs is independent of their local arithmetic. The staged schedule intentionally avoids general concurrent sender arbitration.

## Validation and failure behavior

The device checks local schedule bounds, self-send/self-receive exclusions, per-source receive counts, send-slot uniqueness, and expected-source membership. The initial collective makes locally detected configuration failure a coordinated abort. Cross-PE sender/receiver reciprocity is a **host prelaunch gate** bound to the fixture hash; local configuration checks alone cannot establish it.

During traffic the receiver checks epoch, combined-slot range, expected source inferred from the serialized phase, duplicate bitmap, unchanged unused RX tail, and final completeness. Valid payload words are copied as u32 without conversion. Wrong data is recorded and remaining expected communication still occurs; data failures do not skip collective calls. The owned payload words are checked again before epoch capture.

The nine-word receive buffer has no arbitrary-message safety guarantee: the SDK API accepts neither a capacity nor a returned message length. The authenticated send code is bounded to nine words. Poison/tail checks detect the specified mismatches but do not constitute general oversized-message protection. Malformed-length mutation tests are host-only unless explicitly added as a separate device test.

The bitmap includes owned slots 0–2; successful seen_history is `(1 << (3+halo_count))-1`. Slot tags are combined-slot indices, never global atom IDs. Each error_history epoch has eight counters: bad epoch; bad slot; wrong source; duplicate; changed RX tail; missing slot; collective mismatch; local liveness/owned-data mismatch. A successful run requires every counter and status error total to be zero.

## Resource ledger

| Component | Colors | Queues | Local tasks / DSRs |
|---|---|---|---|
| Message passing | Bank A, 14–18; local communication color16 | input4, output5 | No library-fixed task/DSR IDs; compiler-allocated DSDs |
| Application callbacks | No routable color | None | Send9, receive10 |
| Preserved scalar allreduce | 8 | input/output2 | Tasks17–20; dest/src0/src1 DSR1 |
| Installed SDK memcpy | 20–23 | data0, command1 | System24,27–30; control33–37,40; explicit dest/src1 DSR0 |

Color numbers and local-task IDs are different namespaces. Allreduce's copies of pe.csl and layout.csl are byte-identical to the preserved CHO105 evidence (hashes `6263e528ce2ad37e39b116d6ea348f9852cf45d19401b59602a631431c61c8fb` and `c8cfc8e1ac6dbdffd35fb59d8b615f007ba7988a8e8958bb9dbe44957a0af6d3`). LICENSE and NOTICE accompany them.

The application declares 19 fixed u32/f32 arrays, 470 words / 1,880 logical bytes. This excludes scalars, aliases, imported library globals, alignment, generated code, task tables and stack. Actual resource legality must come from the new compile and per-PE ELF inspection. No fit conclusion follows from 1,880 bytes alone.

## Stable host ABI

H2D u32: config[1], send_count[4], send_local_slot[12], send_destination_slot[12], recv_count[4], expected_source[12], owned_bits[18].

D2H u32: halo_bits_history[72], seen_history[3], error_history[24], status[8], tx_history[108], rx_history[108]. D2H f32: barrier_history[36], config_result[3]. Entry point: `start()`.

- Payload histories are epoch-major; combined slots contain RHS-s then RHS-t.
- TX and RX histories are [epoch,peer,word<9], with destination as the TX peer and source as the RX peer. Inactive entries and padding are 0xdeadbeef.
- Phase barrier triples are [participants, sum_stagecode, sum_epoch_error_count]. Success requires [4,4×(epoch_index×4+source_phase+1),0].
- Configuration result must be [4,0,0].
- status is [protocol_complete, completed_epochs, source_phase, completed_send_batches, completed_receive_batches, sent_entries, accepted_received_entries, total_local_errors].
- Protocol completion code1 is not itself a pass. The host must require exact counts, epochs3, final phase4, zero errors, all payload bits, masks and traces. Code2 is coordinated configuration abort.

The root simulator_driver.py ABI was compared directly with these names, extents, masks, counters, history layouts and padding; no disagreement was found at review time. A local static-export/extent check and staged host replay passed: seven H2D fields, eight D2H fields, all 30 packet payloads matched the frozen fixture, and accepted entries across three epochs were [24,18,27,18] for owners0–3. This replay is not CSL execution. Host transfer ordering remains the runner's separately tested responsibility.

## Remaining gates

Independent source review, one bounded fresh compile, all four compute-PE ELF resource checks, one bounded simulator session if compilation succeeds, complete raw capture, and independent host comparisons remain necessary. This note authorizes no launch, retry, larger solver or performance campaign.
