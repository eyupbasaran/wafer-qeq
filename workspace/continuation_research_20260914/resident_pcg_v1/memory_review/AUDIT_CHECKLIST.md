# Independent pilot audit checklist

These tools validate limited layers. None executes science, invokes the SDK,
compiles code, or certifies a completed QEq solve.

## Source and offline tests

- `capture_audit.audit_source_abi` checks the seven export names, 17 explicit
  backing sizes, 20 H field copies at exact offsets, and the native poison.
  Current named backing is 1,740 B/PE including the timestamp temporary.
- `test_capture_audit.py` tests selected source ABI, a synthetic full capture,
  wrong owners/tags/epochs, incomplete masks, scalar disagreement, clock
  containment/nonadditivity and early/error terminal handling. Its synthetic
  Hp values are deliberately not a matrix product; protocol PASS therefore
  cannot be mistaken for a numerical result.
- `test_linked_pilot_audit.py` builds synthetic ELF64 bytes and tests exact
  backing sizes, missing/duplicated arrays, symbol aliases, unknown extras,
  pointer accounting, overlap, writable sections and truncated files.
- The whole-source callback/control review remains separate. A selected regex
  ABI check is not a proof of source semantics or eventual machine code.

Run locally with Python's unittest discovery over `memory_review/test_*.py`.
Use a fresh bounded capture directory when preserving a test run. Do not repeat
these offline tests inside the VM experiment.

Recorded local evidence on 2026-09-14: `capture-tests-launch-v1` passed 29 tests
and `linked-tests-launch-v1` passed 11 tests. The read-only baseline replay in
`baseline-linked-selfcheck-v1` inspected all 1,000 authenticated seed0 images
and reproduced endpoint 43,616 B / headroom 5,536 B. This baseline replay is not
a candidate compile or pilot runtime result.
After adding explicit runtime-auxiliary rejection, `linked-tests-launch-v2`
passed 12 tests and `baseline-linked-selfcheck-v2` reproduced the same full
1,000-image baseline in 8.114 seconds. Earlier evidence remains unchanged.

## Compile evidence

Run `linked_pilot_audit.py --build <retrieved/build> --receipt-sha256 <sha>
--output <fresh memory_review child>`. It authenticates every retrieved build
file, the compiler process result, and all 1,000 complete nine-array matrix
payloads against the pinned seed0 manifest. Payloads identify logical owners;
ELF filenames do not identify physical placement.

The inspector checks selected source-named backings, all low sections/PT_LOAD
bounds, initialized zero-byte storage where file-backed, no overlap with other
symbolized objects, and complete duplicate patterns of the two large nonzero
matrix arrays. It compares all owners with the authenticated seed0 baseline
and enforces maximum static endpoint <=48,128 B. Unknown pilot-named backing
allocations fail for explicit review. Other new compiler objects and section
deltas are reported for source-level review; no anonymous-copy or stack proof
is claimed. The source's compiler-sized pointers/state and code are additional
to 1,740 B and count through actual linked endpoints.

Before runtime, inspect all reported new object names/ABI changes and the
limiting owner(s), not only the aggregate PASS. Keep any compile or inspection
failure unchanged. Do not lower the 1,024-byte reserve after observing a failure.

## Runtime capture protocol and timing

The exact exports are `pilot_input_bits[6]`, `pilot_status[16]`,
`pilot_vectors[12]`, `pilot_sums[24]`, `pilot_scalars[46]`,
`pilot_h_trace[210]`, and `pilot_time[171]`. Except u16 timestamp words, these
are u32 numerical bit patterns/status fields. The host adapter explicitly
converts its authenticated `(25,40,extent)` transfer arrays into owner-major
`[1000][extent]` lists; this auditor does not guess memory-copy wire order.

`audit_capture(raw, expected_input_bits=...)` checks complete shapes and integer
words, exact pinned initial input echo, common terminal state, full commit masks
and errors, both ordinary H protocol/routing snapshots, scalar bit agreement,
root-only clocks and exact timing containment/additivity. A successful reason1
requires status[15] ==0xF01FF: nine coarse marks, admission, terminal, and both
pre-H guards. The guards pay three ADD and one MAX collective beyond the
24 mathematical SUM calls; their costs remain in the coarse remainder.

Reasons0/2/3/4 return `UNQUALIFIED_EARLY_OR_PARTIAL_CAPTURE`; uncommitted poisoned
slots are never converted to numerical zeros. Local error flags/masks may differ
on a common error terminal. Even reason2 after two updates is kept explicitly
unqualified by this outer audit; retained complete evidence can be examined
separately without inventing acceptance. Missing or inconsistent evidence fails
the structural protocol audit. A reason1 PASS is named
`PASS_COMPLETE_CAPTURE_PROTOCOL_TIMING_ONLY` and leaves every numerical,
compiler-identity, runtime-memory and full-solver qualification flag false.

## Independent numerical layers still required

1. Bind input chi/B, matrix/permutation, source/compiler bytes, launch/capture
   receipts and complete transfer inventory outside this pure capture parser.
2. Extract each actual p/Hp pair from H trace offsets2..4 and8..10, undo the
   saved permutation in the correct direction, and run `dynamic_hp_audit.py`.
   Each input gets its own exact dyadic applicability and gamma117 checks.
3. Assemble q/r pairs from vectors offsets0..5 and6..11; assemble SUM/div/sqrt
   results from scalar offsets0..23/24..42/43..45. Local SUM operands are the
   24 per-PE `pilot_sums` words. Run `recurrence_replay.py` with those actual
   scalar bits and separately qualified reduction association/accuracy evidence.
4. Native division and square-root accuracy require their own reviewed contract;
   observed-scalar replay only establishes trace consistency. Report equation
   errors diagnostically without inventing an after-the-fact tolerance.
5. Keep numerical H accuracy, trace consistency, reduction accuracy, static fit,
   protocol, timing and eventual endpoint convergence as separate verdicts.
   Two resident updates do not constitute a converged QEq solve or publishable
   performance conclusion.
