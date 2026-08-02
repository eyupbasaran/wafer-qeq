# D0R4 repaired WaferQEq target candidate v1

This directory freezes the first repaired WaferQEq target compile candidate
after the successful D0R3 generic SDK 2.10 compatibility probe.  The candidate
is the deterministic 3x1 causal-line package emitted from the checked-in
Experiment016 descriptor interpreter.

The package exercises two distinct `u32` words flowing from PE 0 resident
storage through initially poisoned PE 1 transit storage, across an all-PE
barrier, and into initially poisoned PE 2 terminal storage.  Its exact compile
request targets WSE-3 with a 10x3 fabric and a 3x1 program rectangle.

`package/` is materialized by the existing deterministic
`emit_line_image.emit_source_package` implementation.  Its own canonical
manifest binds every compile input and expected host-side image.  Tests rebuild
the package independently and require byte equality with this frozen copy.

This source package is not executable authority.  Its manifest keeps
`launch_enabled` false.  It must only be supplied to the separately frozen,
one-shot D0R4 compiler-observation runner after compiler-free qualification and
fresh approval.  Compilation, even if successful, cannot establish runtime,
simulator, WSE, chemistry, timing, cycle, performance, or scientific claims.

