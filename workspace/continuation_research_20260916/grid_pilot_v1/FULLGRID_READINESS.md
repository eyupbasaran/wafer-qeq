# 50x30 full-grid readiness, pending selected compile review

This plan creates no candidate, launches no operation, and grants no execution
or evidence promotion. The selected source manifest currently under compilation
is `52e0cee7706890878e8245ad9e939bbb606da4cec974268a31bfa4b724b8e607`,
with owners 0, 49, 51, 621, 775, 1450, and 1499. Its stub grid must never run.

## Minimal full-grid source and linked gate

1. Resolve the selected compiler exit and linked audit separately. A compiler
   exit of zero alone establishes neither the reserve nor the intended ABI.
2. Generate a fresh full candidate only after the selected decision. Reuse
   `generate.py`'s explicit full mode. Require the same kernel, native module,
   ownership/protocol, supporting modules, all 1500 matrix source modules,
   packed coefficient bits, and chi/B bits as the reviewed selected candidate.
   Only the layout assignments, absence of `stub.csl`, and coverage manifests
   should differ. Validate all 1500 assignments independently.
3. Add a separate full-coverage entry point to the new auditor. The current
   selected contract deliberately rejects full mode; do not remove that guard.
   A full manifest has selected_owners=null, real_owner_count=1500,
   stub_count=0, and stub_grid_must_never_run=false. Require exactly owners
   0..1499 by complete nine-array payload identity, once each. Reject every
   stub or partial kernel. The expected set is not inferred from filenames.
4. Reuse the same strict 17 revised backings, four control states, root-only
   clock exception, matrix initializer/range/PT_LOAD checks, duplicate-copy
   scan, and 48128-byte endpoint gate. Report the actual all-owner maximum.
   This is a full-grid static-only result, not runtime qualification.

The fresh full compile needs its own reviewed resource/time envelope and
receipt. Seven selected images do not prove that every other owner fits.

## If the private pilot_v backing is rejected

`pilot_v` is source-private [2]f32 storage. It receives Hp in pilot_h_done and
is read/projected across the callbacks for states 8/9/10 and 18/19/20 before
the residual update. It is not one of the seven SDK exports. A compiler may
legally scalarize it into two persistent objects. Missing the exact 8-byte
symbol therefore fails this particular static representation gate; it does
not establish a numerical error. Conversely, finding the name proves no math.

Preserve the failed audit. A separate read-only diagnostic should inventory
all canonical pilot-prefixed symbols, their sizes, ranges, aliases, section
flags, PT_LOAD coverage and initialization, together with complete static
sections and any relevant compiler debug/IR/disassembly evidence already
returned. Check whether the two elements remain persistent across asynchronous
callbacks. Do not manufacture a contiguous array or infer element identity
from a similar symbol name alone.

If exact compiler-backed element identities and storage safety can be
demonstrated, a separately reviewed representation-specific ABI version could
accept only that precise split layout. Preserve all seven full exported
backings and four control states. If evidence is insufficient, retain the
failure and choose an explicit source change or additional bounded diagnostic.
Never weaken the existing checker automatically in response to its result.

## Runtime, placement and numerical gates

- Adapt the one-session driver to width=50, height=30, owners=1500, local size=2.
  The single H2D input has four words per PE. The seven terminal extents are
  4, 16, 8, 24, 46, 200 u32 words and 171 u16 words. Preserve the widened u16
  transport evidence, exact wire conversion and terminal input echo checks.
- Before launching the full build, audit materialized runtime auxiliaries with
  their own formats. ELF physical-address decoding remains descriptive, not an
  authoritative logical-to-physical mapping proof. Successful SDK ID resolution,
  all seven complete readbacks, exact per-owner input echoes, routing receipts
  and both independent Hp checks provide the required functional placement and
  export evidence for this pilot; they do not certify arbitrary future inputs.
- Update the capture audit from the authenticated 100-word H schema, root=1499,
  two committed vector entries, 11-bit owner tags and the actual regenerated
  three-phase schedule. Preserve complete status/callback/terminal validation.
- Update recurrence replay to ordered local two-term sums and the actual
  50x30 collective association. Independently validate both H products using
  the exact frozen matrix and new native association/error analysis. Old
  three-lane replay and old geometry-dependent bounds are not applicable.
- Audit both q/r updates, all scalar operands/results, input identity and the
  complete protocol trace. A successful two-update pilot still establishes no
  full-solver convergence, end-to-end acceleration or physical-chip performance.

## Stack and runtime memory

Inspect any actual stack/spill metadata and emitted call information available
after compilation. The 1024-byte static reserve is fixed engineering slack,
not a measured stack bound. Review callback/control flow, recursion absence,
and persistent state lifetimes; do not infer a bound from symbol names.

The existing ABI policy explicitly permits a separately bounded two-update
simulator pilot when no bound is available, with runtime memory fit labeled
unproven. Thus missing metadata is not automatically a permanent blocker.
Runtime materialization checks, external process custody, one terminal readback
and simulator termination remain separate gates. Passing one bounded execution
does not retroactively prove a general stack bound.
