# Shared checked arithmetic engine: pre-measurement decision

Start from the measured ordinary-only source, not the rejected trace-copy
candidate or accumulated helper annotations. One runtime-opcode noinline engine
contains the original add, multiply and divide operation bodies. Three tiny
wrappers use literal opcodes. The shared result check executes once per valid
operation. Division guards, early returns, result bits and counters keep their
original order. Subtraction still flips the sign then adds. No FMA, reciprocal
approximation, parallel arithmetic, changed reduction association or new arrays.

Motivation: the current owner519 barrier_done symbol is 14008 bytes; multiple
checked arithmetic operations are embedded there. Source attribution of every
byte remains unavailable. Separate add/mul outlining was insufficient on the
older baseline. This candidate explicitly shares the three-op implementation
and includes division; it is not automatic promotion of those retired flags.
Code saving is uncertain because the compiler may clone or rearrange routines.

The source review compares every copied operation body, its scratch writes and
DSR loads, and the division logging tail. Existing synchronous memory DSRs are
retained. No callback can run during an unfinished asynchronous operation here;
the legal callback ordering remains unchanged. A new noninlined call boundary
still needs compiled call-stack review and full-grid numerical validation.
Source equivalence is not a proof of compiler behavior or arbitrary corruption.

At most one 240-second selected compile in a fresh namespace, no automatic retry.
The four-real/996-stub grid must never execute. Compare raw sections and all
named allocations to original, inspect and measured ordinary sources. Advance
only after all four linked endpoints satisfy 48128 bytes. If linking fails and
any owner saves less than 2048 raw bytes versus ordinary, retire this candidate
as a fit intervention for this window. No reserve or correctness gate changes.
No code-size or compiler-wall-time result establishes scientific speedup.

The current bounded window still ends 2026-09-15 13:15 UTC. Do not begin a compile
without the complete transport margin. No full-grid run is authorized by this
selected diagnostic; it needs its own complete source, fit and runtime review.
