# Post-Hq scalar suffix source contract

This fresh binary has no matrix, H application, charge projection, SpMV module,
transpose, PCG, or global q replication. Supplied q is the saved already-projected
charge paired with supplied Hq. Its scalar-test geometry is not a full-water
matrix-layout or integrated-checkpoint fit claim.

## Ownership and arithmetic

Parameters are exactly pcols=8, prows=8, nrows=3000, local_size=47. PE(x,y)
owns index 47*(8*y+x)+j. All PEs have47 valid lanes except(7,7), which has39.
Eight final padding positions in each input vector are positive-zero bits;
they are echoed but never enter any arithmetic. Output vector pads stay DEADBEEF.

Local SUM is separately rounded FP32 addition from positive zero, visiting valid
j in ascending order. Common allreduce is copied byte-for-byte from the qualified
packing source: each row accumulator seeds its own x7 value, then adds x0..6;
the final root seeds row7, then adds rows0..6. No global zero seed is inserted.
All columns physically reduce; each scalar lane requests112 fabric additions,
of which63 are in the final root dependency. Length-three lanes remain independent.

The fixed math sequence is:

1. g0=RN32(Hq+chi). SUM3(local g0, local chi, local q).
2. Divide the first two global sums by FP32(3000); separately subtract to obtain
   g1,chi1. SUM3(local g1, local chi1, local abs(q)).
3. Divide/subtract again to obtain g2,chi2. Save r=-g2 and b=-chi2 by sign-bit
   flip; square g2 and chi2 with separately rounded multiplies.
   SUM3(local g2-squares, local chi2-squares, positive zero).
4. num=sqrt(global g2-squares); den=sqrt(global chi2-squares).
   eta=num/den, or num when den is zero. xi=abs(global q sum)/global abs(q)
   sum; if that L1 sum is zero, require every valid q to be zero and set xi=+0.
   The gate requires no numerical/protocol error, eta<=FP32(5e-7), xi<=FP32(2^-24).

The reused one-element @fadds/@fmuls helpers pin separate addition/product
rounding. Division uses scalar f32 `/` with runtime operands; sqrt uses the SDK
`<math>.sqrt` precedent. Their exact rounding is not established by source review.
Native observations must match the independent RN32 oracle bit-for-bit or this
unit fails qualification. No reciprocal rewrite, fused multiply-add, scaled SDK
allreduce_nrm2 algorithm, or tolerance relaxation is authorized. Nonfinite or
subnormal inputs/intermediates are rejected; invalid sqrt arguments are recorded
and replaced by a safe zero solely to drain the fixed failed protocol.

## Exports

All arrays use host order[y,x,word]. H2D inputs are input_bits:u32[141], laid out
q47,Hq47,chi47, and run_config:u32[1], consecutive epochs1..3 for host labels A,B,A.
Input arrays are device-read-only and may also be read back.

| Export | Extent/type | Meaning |
|---|---|---|
| input_echo_bits |141 u32|Copy of every input bit, including +0 padding|
| vector_bits |423 u32|Nine47-lane blocks: g0,g1,g2,chi1,chi2,r,b,g2sq,chi2sq|
| local_sum_bits |9 u32|Three local SUM packets, phase-major|
| global_sum_bits |9 u32|Three completed global SUM packets, phase-major|
| scalar_bits |8 u32|mean_g0,mean_chi0,mean_g1,mean_chi1,num,den,eta,xi|
| gate_status |4 u32|numeric-valid,eta-pass,xi-pass,joint|
| body_status |12 u32|Success vector below|
| wrapper_status |12 u32|Existing wrapper receipt below|
| time_words |6 u32|Root-only48-bit t0 then t1, each low/mid/high16-bit words|
| cumulative_errors |1 u32|Sticky across all three calls; never host-poison|
| precheck_result |3 f32|[epoch,1,0]|
| ready_result,done_result |each3 f32|[64,64*epoch,0]|

For epoch e, valid count v, root flag r, successful body_status is
`[1,e,4,3,3,v,1,9*v,8,0,1,1]`: prepared,epoch,phase,SUM calls,SUM callbacks,
valid,reset,vector commits,scalar commits,local errors,finish,gate evaluations.
Successful wrapper_status is `[1,e,2,0,r,r,1,1,1,1,e,e]`.
A mathematically rejected checkpoint still has numeric-valid=1 and normal
successful protocol status; its joint gate is0. No claim of acceptance follows
from protocol success alone.

Host may poison vector/local/global/scalar/gate/body observations with A5A5A5A5.
The device resets numerical observations to DEADBEEF and gate/body counters to
zero, independently of host poison. Inputs are echoed during preparation.
Every expected live vector/scalar/local/global word is written once; masked
vector words remain poison. Failed common PRECHECK/READY suppresses all body
math uniformly and is rejected by the expected-count checks.

## Protocol and resource handoffs

Each call has PRECHECK_MAX3, READY_SUM3, three math SUM3 calls, DONE_SUM3: six
allreduce invocations, of which three are mathematical. Root t0 is immediately
before READY broadcast, t1 immediately before DONE broadcast. PRECHECK and final
DONE release/validation are outside the interval; preparation, all math, local
observations and DONE gather are inside. This is not pure arithmetic timing.

Use only common allreduce color7, IQ3/OQ6, local tasks8/9/22/23 and
destination/source0/source1 DSR1. The arithmetic helpers use destination DSR2,
source0 DSR1, source1 DSR3. Helpers run only after the previous allreduce callback
has completed its transfer/teardown lock, and before the next SUM is armed.
No matrix/vertical/horizontal/message-passing resources are instantiated.
Armed-state violations return without reusing live storage and may intentionally
await the bounded watchdog; ordinary numerical errors retain the fixed schedule.

The source keeps the exact common module, including its per-call timestamp and
unreachable norm helper declarations. Compiler elimination/resource allocation is
not assumed. Explicit arrays in kernel.csl contain785 four-byte words plus six
two-byte timestamp words (3,152 bytes); scalar state, alignment, library code/data,
stack/spills and generated SDK auxiliaries are additional and require fresh checks.

## Exact source-level work census

For v valid lanes per PE the body executes13*v rounded add/sub operations and
2*v rounded multiplies: initial gradient v adds, four projections4*v subtracts,
and eight valid-lane local sums8*v adds. The third packet's zero lane performs
no local fold. Across3000 entries these are39,000 add/sub and6,000 multiplies.
The three three-lane global SUMs additionally request1,008 fabric additions
(567 in the final root dependencies), separate from protocol collectives.

Every PE executes four mean divisions, two sqrt calls, and zero/one each eta/xi
division according to the specified zero branches. Sign flips/absolute value are
bit operations. Add/multiply helpers explicitly request43*v DSR loads,28*v
scratch stores and15*v result loads; this excludes compiler lowering of scalar
division/sqrt and is not a retired-instruction or latency count. Input echo141
words, nine live vector writes9*v, local/global packets18 words and scalar8 words,
plus poison/reset/status work, are paid diagnostic costs.

Pinned common source SHA-256:
pe.csl `9d1d28edb72e757ecfe07d5bd18514bf729186bf5faac994b391d6c5346b8fa3`;
layout.csl `c8cfc8e1ac6dbdffd35fb59d8b615f007ba7988a8e8958bb9dbe44957a0af6d3`.
