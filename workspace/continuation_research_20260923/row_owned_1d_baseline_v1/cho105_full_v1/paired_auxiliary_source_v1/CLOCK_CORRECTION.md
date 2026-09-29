# Full-solver timing correction

The frozen paired component enables TSC at each external H call. The full
solver uses that function internally, so the first preview inherited a second
clock enable after its cold-solve timestamp. The additive v2 derivative removes
only this inherited per-H enable. It retains the one enable immediately before
the full solver's initial root timestamp and startup collective. No assertion
about whether repeated SDK clock enables reset the counter is needed.

The measured resident interval excludes local array initialization and input
validation before that timestamp. It includes the startup collective, solver
work, H calls and terminal consensus, ending before command-stream unblock.
This matches the intended ABI5/6 timing boundaries. The frozen component,
version-one source, tests and preview remain unchanged. Source arithmetic,
collective ordering, guards and endpoint gates are byte-identical to v1.
