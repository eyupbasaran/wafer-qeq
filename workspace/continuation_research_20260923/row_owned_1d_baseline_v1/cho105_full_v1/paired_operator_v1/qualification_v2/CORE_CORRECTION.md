# Additive ABI7 terminal-state oracle correction

The frozen native kernel defines IDLE=5 and writes status[3]=IDLE in its DONE
callback before releasing the command stream. Qualification v1 incorrectly
expected zero in this field, and its synthetic capture duplicated that error.

This v2 changes only the host contract and synthetic H-status fixture. It binds
the literal and terminal assignment directly to the authenticated native source;
the regression accepts source-derived 5 and rejects zero for every H epoch.
Driver, arithmetic oracle, wire checker, input generator, native candidate,
matrix, protocol counts and 8-H/8-SUM scope remain unchanged. The existing
qualification/fixture-v1 input archive is authenticated and reused in place;
no fixture or expected result is regenerated.

No actual CHO product, compiler, simulator, network call or native qualification
is performed by this correction. Tests exercise toy products and read-only
input checks only. Original v1 source and evidence stay preserved. Outer and
compile-v2 admissions are separate peer-owned files and must point to this
corrected core before any native operation.
