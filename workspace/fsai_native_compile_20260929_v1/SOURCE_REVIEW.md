# Prospective ABI31 source review (before the only compile)

Scope: same-author, separate-decoder local checks plus manual control-flow
review. This is not an independent external review or a native execution pass.
The six tests in `test_source.py` passed before the source package was frozen.
The actual test stdout/stderr are retained under `compile-v1/`.

- All 1,284 G coefficient bit patterns and their CSR coordinates reconstruct
  the preserved factor exactly. GT is the exact bit-preserving transpose.
- All 35 owner schedules, 21 expected phase counts and both demand masks match
  the frozen E3a design. The layout-only module passes only one row to each PE.
- 42 of 44 parent files are unchanged. Removing the four additive dispatch
  hooks, ABI identifiers and additive factor/export sections reproduces the
  parent kernel exactly; the old solver's arithmetic is not rewritten.
- Old exports remain. The old full Jacobi solver remains source-reachable via
  `start`; its linked retention still needs ELF/symbol review after compilation.
- Product/epoch cap is **4**, for packet qualification or setup+apply, not the
  earlier design's general 402-product solver horizon. No FSAI-PCG integration.
- Private readiness MAX agrees epoch/kind/purpose/mode before MP traffic.
  Every scheduled phase ends in a common SUM; physical sends and receives are
  counted even if an application tag is invalid. Sticky errors drain the
  predefined remaining phases, then fail. Arithmetic occurs only after complete
  gather coverage and phase completion; G-to-GT handoff uses another readiness
  agreement without returning to the host.
- Task22 is reused only through the preserved all-reduce external-completion
  hook while that module is in DONE. The root timing hook returns immediately
  during factor collectives. No new task/color/queue IDs are allocated. The
  parent MP/H/AR resource assignments and temporal DSR reuse are preserved.
- Closed senders issue exactly five words. The SDK receiver trusts its own
  message header length; arbitrary SDK-header corruption and spurious callback
  activation remain outside this qualification contract. Callback loss or routing
  failure must time out in a separately authorized qualification, not be retried.
- Scalar f32 multiply and add are explicit separate instructions in canonical
  CSR order from +0. Normal numbers and signed zero are accepted; nonfinite or
  subnormal operands/results set a failure. This is a stricter qualification
  restriction, not proof of native compatibility with the host reference.
  No acceptance tolerance is introduced or relaxed.

Static declared new data maximum is 1,942 B/PE: the corrected E3a 1,914 plus
16 B host configuration and 12 B scalar arithmetic scratch. This is not total
linked memory: code, SDK state, alignment, spills and dynamic stack are not
assumed zero. The existing 48 KiB limit and 1,024 B static reserve remain intact.
Compiled fit alone cannot satisfy the full resource/retention gate while any
of those obligations is unknown. Therefore no simulator follows automatically.

The fresh custody wrapper pins the instance, boot, host key, SDK image/helper,
guard and package hashes; refuses outstanding jobs/conflicting named compute
processes; admits only a full 4,380-second remaining envelope; caps one compiler
at 1,200 s with a 1,440 s outer wait and shared 120 s fallback termination;
caps receipt publication/retrieval/ACK; and prohibits automatic retries.
The named-process census is not a proof about arbitrary process semantics.
