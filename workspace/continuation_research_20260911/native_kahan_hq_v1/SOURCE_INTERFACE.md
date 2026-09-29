# Ordered-Hq CSL interface (prospective, source-only)

Fixed six resident calls s,t,q,s,t,q; `run_config: u32[1] = [epoch]`, consecutive
epochs1..6, every call performs Hq. This is not a full checkpoint or a solver.
Host arrays are `[y,x,word]`; native prefix export is interleaved sum/correction.

Upload the unchanged original matrix buffers once and `row_input_bits: u32[3]`
per call in row-owned mapping `24*y+3*x .. +2`. Source retains the existing square
transpose to native ownership `24*x+3*y .. +2`, native vertical q gathering,
separate Q_READY protocol collective, east49 state carry and west25 result return.

| Symbol | Type/extent | Successful final value per PE |
| --- | --- | --- |
| run_config | u32[1] | [epoch] unchanged |
| row_input_bits | u32[3] | Frozen uploaded row-owned words, unchanged |
| x_tx_buf | f32[3] | Transposed native-owned input words |
| q_column_bits | u32[24] | Input global entries24*x..24*x+23 |
| prefix_bits | u32[48] | After this PE's block: sum0,c0,sum1,c1,...,sum23,c23 |
| output_bits | u32[3] | Final canonical Kahan sums for global rows24*y+3*x..+2 |
| y_local_buf | f32[3] | Same output words, no sum+correction finalization |
| carry_rx_bits | u32[49] | For x>0: tag, predecessor sum24, predecessor correction24; x0 all deadbeef |
| return_rx_bits | u32[25] | For x<7: tag, final rowband sum24; x7 all deadbeef |
| native_status | u32[24] | Defined below |
| body_status | u32[4] | [1,1,1,1]: preparation, gather start, full native callback, fixed workmode |
| wrapper_status | u32[12] | [1,e,2,0,r,r,1,1,1,1,e,e], r=1 only at root(7,7) |
| cumulative_errors | u32[1] | Zero; sticky across calls, never host-poison |
| precheck_result | f32[3] | [e,1,0] |
| ready_result,done_result,transpose_init_result,q_ready_result | each f32[3] | [64,64*e,0] |
| transpose_phase_results | f32[6] | [28,28,0,28,28,0] |
| transpose_status | u32[12] | Existing mode1 transpose contract below |
| transpose_received | u32[4] | Existing off-diagonal received epoch/owner tag and row-owned payload; diagonal poison |
| time_words | u32[6] | Root t0 low/mid/high then t1 low/mid/high; nonroot zeros |
| q_ready_time_words | u32[3] | Root tq low/mid/high; nonroot zeros |
| q_ready_clock_status | u32[1] | Root[1], nonroot[0] |

Let d=int(x==y). Transpose status is `[e,1,1,2,1-d,1-d,d,1-d,3,2*(1-d),0,1]`.
Off-diagonal transpose packet tag is `(e<<16)|(x*8+y)` at receiver(x,y), and its
three words are the source peer(y,x)'s uploaded row-owned input. Diagonal
`transpose_received` is all0xdeadbeef; its native input is copied locally.

The horizontal packet tag is `(e<<16)|(kind<<12)|(y<<8)|sender_x`. Kind1 is east
carry (expected sender x-1), kind2 is west return (expected sender x+1).

Native status success is
`[e,1,1,255,1,y,7-y,1,1,1,1,int(x>0),1,nnz,int(x<7),int(x<7),3,int(x>0),1,0,int(x>0),int(x<7),8,4*nnz]`.
Its fields in index order are epoch, reset count, starts, q chunk mask, local
chunk commits, chunks from north, chunks from south, north physical reset-send
completion, south physical reset-send completion, Q_READY callback count, carry
permission, east receive completion, local computation count, products, east
send completion, west receive completion, owned output commits, west send
completion, final completion count, local errors, east tag checks, west tag
checks, final phase8, rounded add/subtract count.

Host may poison output_bits, prefix_bits, q_column_bits, native_status,
carry_rx_bits and return_rx_bits with0xa5a5a5a5 before each call. Native reset
writes0xdeadbeef to all numerical/packet observation arrays, zeros status then
sets epoch/reset, and commits every expected word once. Wrapper resets all
wrapper/transpose/clock receipts; x_tx_buf is device-poisoned before transpose.
Do not upload x_tx_buf or poison cumulative_errors. Matrix and input readback
identity remains a separate host audit requirement.

All timestamps use the same root's48-bit counter. t0 is recorded just before
READY broadcast, tq just before Q_READY broadcast, and t1 just before DONE
broadcast, after the corresponding reductions. Total=t1-t0. Frontend=tq-t0 pays
READY release, preparation, transpose, vertical gather and Q_READY reduction.
Tail=t1-tq pays Q_READY release, ordered carry/return, observations and DONE
reduction. Final DONE broadcast/callback validation is outside these intervals
but still required. No cross-PE subtraction, wrapper subtraction or pure-kernel
claim is permitted. Q_READY is additional protocol work, not a mathematical
checkpoint reduction; eight sequential column-block computations are paid.

Source status does not establish compiler syntax, resource allocation, physical
completion, native rounding, memory fit, transport liveness or performance. The
actual source and host readback contract must be frozen together before any
future authorized compiler/runtime gate. Full-checkpoint projections, statistics
and decisions are deliberately absent.

Implementation retains the original vertical route/queue/task bindings and
physical reset callbacks. Its live initialization resets vertical control flags
and receive-buffer ownership only; old directional/owner numerical diagnostics
are not reset or exported. Some legacy declarations/functions remain unreachable
source context and may be removed by the compiler; allocation is not assumed.

Resource-state violations (an armed RX/TX, reentrant phase or repeated control
entry) record a sticky error and return without accessing the live packet or
reloading its DSRs. Such an internal protocol failure may deliberately await the
bounded outer watchdog. Data/tag/arithmetic errors instead retain the fixed
transport schedule where safe, and are rejected through status/error checks.
