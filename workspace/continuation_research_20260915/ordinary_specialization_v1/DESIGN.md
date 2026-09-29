# Ordinary-only resident specialization

This candidate makes an existing restriction explicit: the resident pilot
performs two ordinary mode-0 H calls. It does not support the preserved native
module's separate canonical-Kahan mode-1 capability.

The candidate starts from the measured inspect-only source. It retains the
`pilot_inspect` noinline annotation and none of the retired add/mul/sum/dot flags.
The complete source tree changes only `kernel.csl` and
`hypersparse_spmv/pe.csl`, through the four exact anchors in `SOURCE_REVIEW.md`.
Both changes are independently reversible to pinned parent hashes.

Native `h_mode` becomes constant zero, its runtime assignment disappears, and
`start_h` rejects every nonzero mode. The wrapper still supplies its runtime
mode argument, preserving detection rather than replacing it with a literal.
The wrapper's unexpected Q_READY branch retains its snapshot, checks and BODY
assignments, then records an error and enters the existing common DONE path.
It no longer references `begin_carry`.

All 1,000 matrix modules, the other five support modules, layouts, stubs, math
fragment, collective implementation and exported evidence remain unchanged.
The 241-word private HQ packet reset and 75-word exported poison reset remain
in source. No storage or validation loop is manually removed.

The intended compiler opportunity is removal of unreachable mode-1 branches
and their arithmetic/transport helpers. Successful source generation does not
establish actual elimination, fit, speed, numerical equality, or safe stack
depth. Ordinary mode-0 semantics require subsequent full-grid qualification.
Unsupported mode-1 and unexpected Q_READY behavior deliberately changes;
general corrupted-state equivalence or recovery is not claimed.

The selected 40-by-25 layout contains four full kernels (owners 0, 41, 519, 999)
and 996 stubs. It may be used for compile/object inspection only and must never
run. Source ABI checks continue to report 1,740 named pilot backing bytes per
PE; they do not measure total SRAM use. The 48,128-byte linked endpoint gate,
exact coefficient checks and process custody remain separate and unchanged.

The generator authenticates paired and inspect-only source lineage, applies
unchanged parent audits to their exact supported source, then checks the actual
specialized kernel/native ABI and exact reversals. It never substitutes a new
native hash into an old full-grid gate. The new manifest explicitly names the
one native lineage exception and the preserved five supporting modules.

## Prospective decision, before compilation

Advance to the full-real-grid compile only after selected linking and the
independent four-owner ABI/matrix/reserve gate pass at endpoints <=48,128 B.
If linking still fails, this structural direction merits one further targeted
fit intervention only if it saves at least4,096 raw allocated bytes on every
selected owner versus inspect-only, with every allocation change explained.
Any missing pilot diagnostic, ordinary buffer, coefficient, or protocol check
blocks promotion pending review; a smaller raw total alone cannot pass it.
Retired annotation variants are not automatically combined with this change.

No full-grid runtime may start from the selected stub layout. Full-grid static
qualification and numerical/protocol validation are required separately.
