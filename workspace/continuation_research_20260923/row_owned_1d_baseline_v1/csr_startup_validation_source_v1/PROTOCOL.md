# Strict-policy CSR startup-validation preview

This isolated source preview starts from frozen selective/exact candidate
72ead088882f2602e2f4789c180e7e223da579d4639140004ad10a080d616a34.
It retains online 5e-7, offline residual/charge 1e-6, neutrality 2^-24,
all P2 projections, period16, maximum200 updates and maximum400 H calls.
No complete candidate, compiler, runtime, numerical solve or operational controller is created.

The only changes are a split of validate_input_matrix and one startup call.
Its run/epoch/mode checks and checks of the current three input words stay per H.
The exact CSR row-pointer, column-bound/order and coefficient-regularity loops
move to validate_csr_once, with their four error() sites changed to pilot_error().
The call runs after pilot_clock_at(0) and before the existing phase100 census.
Thus setup cost remains inside the full-solver timing interval. An invalid local
CSR contributes an error to that census and enters terminal reason3 before any H.
The per-H status reset cannot erase pilot_status[7]. No new array or flag is added.

All other functions are unchanged, including the exact-copy gather, replicated
global_q regularity scan, owned-word echoes, arithmetic-result checks, row dot
products, callback guards, lifecycle/counters and solver gates. The parent layout,
matrix initializers and SDK sources remain byte-identical. Successful-path counters
are unchanged; invalid CSR is now rejected during startup instead of the first H.

This is explicitly a different corruption-detection policy: CSR is checked once,
not rescanned on every H. It assumes one cold solve, authenticated compiled CSR,
and no host matrix/alias writes or intentional on-device matrix updates. It does
not promise detection of CSR memory corruption introduced after startup. All
dynamic vector/mode/epoch checks and final independent endpoint gates remain.

For H products following a valid completed startup, the source-loop reductions
are (H-1)*1,259,670 active-entry iterations and (H-1)*3,000 row-boundary iterations.
At H=1 there is no reduction; an early exit with H=0 now pays startup validation.
These are source-loop counts, not instructions, cycles or a solver-iteration prediction.
CSR validation is outside READY-to-DONE in both versions, so this change cannot
be credited as reducing that per-H interval. A future matched measurement must
compare full cold-solve intervals and preserve the paid setup.

Zero new payload bytes does not prove unchanged code size, stack, alignment,
compiled fit or runtime correctness. These require a later separately authorized
compile/run. This preview makes no speedup or novelty claim.
