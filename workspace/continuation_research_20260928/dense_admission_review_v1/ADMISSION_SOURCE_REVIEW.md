# Independent ABI27 admission source review

28 September 2026. Verdict: **GO for root-controlled local publication of the
historical compile admission at the exact reviewed source below.** This is not
runtime admission or permission to launch a solver. No blocker was found.

## Reviewed identities

| File | SHA-256 |
| --- | --- |
| `dense_admission_tools_v1/assemble.py` | `44f05a75b9e933dbdaeb5845e85d534c372f327ab282456e626abddbe8df2bbf` |
| `dense_admission_tools_v1/test_assemble.py` | `1b7841ac9607d74c5d36461eb7aa45a3eb7e7480a5de06709d9140b67d5c9524` |

Both files were read completely, together with the inherited preparation and
ACK verifier sources. The existing ABI27 portable, raw and numerical contracts
were reviewed separately in `ABI27_CONTRACT_REVIEW.md`. The author's preserved
`tests-capture-v1/result.json` reports one terminated run, exit 0, 13 test groups
and 5.9408 seconds. Its tests include the read-only actual-evidence join under
subprocess, network, `Path` write and directory-creation blocks. This reviewer
did not run `verify()`, publish an admission or repeat that test operation.

## Evidence joins that support the verdict

- The producer identities are pinned before imports. Static-checker, initializer,
  ELF-parser and memory-checker identities are joined to the preserved static
  result. The latter remains a compile-time proof with its original limits.
- The actual captured ACK is checked against the authenticated ACK producer,
  exact historical manifest and receipt. The emitted source, command, intent,
  stdout, result and terminal transport must agree; typed counts, successful
  termination, empty stderr and the unarmed guard state are checked. Merely
  copying a `compile_ack_verified` flag cannot satisfy this construction.
- All 1,004 source files and 1,018 build files are joined to the closed returned
  receipt, candidate, prepared package and static inventories. The RPC document
  comes from that exact build. The proof checks 20 arrays plus `start`, unique
  declaration ordinals, pointer aliases, native types, source extents and the
  fixed 28-read portable plan.
- Native f32 pointers captured as u32 bit patterns are handled deliberately.
  In particular, retained matrix values and reduction-result arrays are not
  incorrectly required to be native u32 pointers.
- Cold chi/B input words are recomposed using the pinned input producer and
  original method archive/permutation. This path does not read a saved solution
  or recompute a reference solve.
- `publish()` is the sole publication path. It verifies first and accepts only
  a fresh direct `admission-vN` child. Existing artifacts are not overwritten.

## Limits the future runtime must preserve

The admission concerns the historical 26 September compile, not the VM's
current boot, process state, deadline or a new runtime authorization. A future
outer adapter must bind the exact newly published admission hash and producers,
recheck its complete build inventory, and establish fresh runtime custody.

The ABI27 host reads only the first 16 CSR value/column slots per PE. Full row
pointers and owner tags are read. Neither the all-owner static initializer proof
nor the RPC join proves loaded full-CSR persistence, dynamic ELF symbol addresses,
dynamic stack safety or a complete numerical trajectory. Those flags correctly
remain false. The exact serial Neumaier arithmetic, 1,000-PE geometry, 28 reads
and widened-u16 decoding semantics must not be replaced by ABI30 assumptions.

The local raw-audit status can accompany a preserved capped or numerically
unaccepted solve. Final solver acceptance must separately require
`numerical.online_and_independent_endpoint_pass is True` and the unchanged
endpoint gates, together with actual outer runtime/receipt/ACK/log custody.

`check_admission()` is a consistency check on the producer's output, not an
independent proof of arbitrary supplied inventories. Trust comes from the pinned
`verify()` construction and the root-authenticated admission bytes. The source
review does not establish a 3,000-row successful native solve or a speedup.
