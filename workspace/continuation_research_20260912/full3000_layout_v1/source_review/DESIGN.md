# Full3000 resident solver: source-backed layout and lifetime proposal

12 September 2026. Planning only for frame997, not an implementation or fit PASS.
No matrix array was opened, H applied, system solved, compiler/simulator invoked,
or network connection made for this review. The only executed calculation was
enumeration of the fixed 1,000-owner permutation, independent of matrix data.
All source identities are in [source_inventory.json](source_inventory.json).

## Decision and unresolved arithmetic boundary

Target one cold, resident projected-Jacobi solve with the existing policy:
q=+0, initial paid checkpoint, period16/recursive-candidate/cap checkpoints,
at most200 updates, first online acceptance before cap return, and fresh-residual
restart after every failed nonterminal checkpoint. No history vectors or auxiliary
s/t solve belong to this first cold-frame path. Keep both ordinary Krylov H and
canonical Kahan checkpoint H; do not replace either with saved Hq.

The previous scalar unit **failed** its strict RN32 contract at the SDK sqrt
boundary on B. Its vectors and SUM packets matched; num and consequent eta did
not. This proposal neither relaxes that failure nor specifies a replacement sqrt
contract. Native scalar semantics and independent endpoint criteria must be
prospectively resolved before an integrated scientific execution. The old host
iteration/checkpoint schedule is not a predicted native trajectory.

The fullwater ordinary source is a second arithmetic issue: its north path visits
columns in reverse order, south path forward, and the local chunk joins whichever
direction becomes available. Owner accumulation depends on train progress;
`y += x*H` leaves scalar fusion/lowering unspecified. It is not canonical CSR
arithmetic. Preserve and qualify that explicit native path, or deliberately choose
a new deterministic ordinary path before implementation; do not label either
host-bitwise by inheritance. Ordinary sum-only ordered carry could share the
Kahan transport, but introduces40 serial stages on every ordinary H and is **not
selected here**. It is an engineering fallback, not a free optimization.

## Matrix and persistent vector ownership

Use40 columns x25 rows of PEs. PE(x,y) retains matrix block
H[120*y:120*y+120,75*x:75*x+75]. All resident solver vectors use row ownership
global_index=3*(40*y+x)+lane, lane0..2. The native vertical input owner instead
holds global_index=3*(25*x+y)+lane. Both cover exactly3000 entries without padding.

Let M,C,R be the current frame's maximum local nnz, nonempty columns, and nonempty
rows, derived by the root's separate structural counter. C<=75 and R<=120;
M and all compressed offsets/counts must fit the source's u16 indexing. The old
M=2213 belongs to a different1,259,866-entry matrix and is not a frame997 result.
Matrix buffers use the existing CSC-like encoding: `mat_rows_buf` indexes the
sorted `y_rows_init_buf`, not the dense row directly. Decode dense row as
`y_rows_init_buf[mat_rows_buf[position]]`; check canonical coordinate uniqueness,
sorted columns/rows, positive column lengths, contiguous offsets and exact nnz
coverage. Missing entries do no arithmetic. No matrix/global-vector replication.

## Concrete rectangular row-to-input permutation

For physical owner k=40*y+x, destination physical owner is
f(k)=40*(k%25)+floor(k/25), i.e. destination coordinates(floor(k/25),k%25).
At target(x,y), source physical owner is25*x+y, whose physical coordinates are
((25*x+y)%40,floor((25*x+y)/40)). Applying the square `(x,y)<->(y,x)` rule is wrong.

Use the existing `<message_passing>` API with one sender OR one receiver per PE
per phase. A deterministic three-phase schedule is generated from f alone:

1. Decompose f into directed cycles; begin each cycle at its least owner and
   enumerate successive f edges. A length1 cycle performs a local three-word copy.
2. For even cycles, assign edge i to phase i%2. For odd cycles, alternate0/1 for
   all but the final edge, which belongs to phase2.
3. Embed each PE's incoming/outgoing phase and destination/source coordinates as
   compile-time constants. No1,000-entry routing table is replicated on a PE.

Pure-coordinate enumeration gives4 fixed owners(0,333,666,999), two3-cycles,
two9-cycles and54 eighteen-cycles. Phase0/1/2 has496/496/4 directed messages.
Every phase is an endpoint matching: no PE both sends and receives. This avoids
the synchronous-header cyclic wait of an all-send permutation. It does not alone
prove SDK fabric routing or congestion behavior for arbitrary destinations.

Use separate immutable tx[4]u32 and rx[4]u32: nonce/source tag plus three bitwise
payload words. Every nonfixed owner sends once and receives once; fixed owners
copy once. Total996 messages,3,984 application words; no matrix-dependent count.
Manhattan payload model is85,088 word-hops including these tags, excluding SDK
headers/control and without asserting actual routes follow that model.

Each phase begins only after the preceding common allreduce has fully drained.
Arm the one expected callback before calling `send_message`/`recv_message`.
After physical completion validate source/nonce and commit rx to x_tx_buf. Keep
the row-owned source vector unchanged across all three phases. All PEs, including
idle ones, join a phase-completion SUM packet of sends/receives/error-bit. Expect
[496,496,0], [496,496,0], [4,4,0]. Do not let a local data error suppress subsequent
scheduled receives; finish fixed traffic, then stop on common error. Armed-state
or phase violations fail closed before buffer reuse and may hit the watchdog.

The first-safe port retains `mp.init()` plus an INIT collective at each H entry,
as in the qualified square wrapper. Three phase collectives follow it. Initialize
only once per solve later only with an explicit SDK/repeated-use proof. Local
commit and send callbacks precede each phase barrier; the last barrier authorizes
the native vertical stage. MP and AR share task22 through the already implemented
external-completion hook, only while common AR is STATE_DONE.

## H products and mandatory handoffs

One combined native module must dispatch ORDINARY/KAHAN modes; importing both PE
modules would double-bind the same tasks/queues. Matrix and x/y buffers are shared,
but mode is a globally agreed invariant for the entire H call. Increment an H
nonce for every ordinary or checkpoint product, including the initial zero-q H.
At most200 ordinary plus201 checkpoint calls under the policy fit a16-bit nonce.

For ordinary H, retain the existing north/south double-buffer computation and
sparse east/west owner reduction. The source's physical reset-complete flags,
not reset-request flags, guard transition to horizontal resources. Completion
must include both horizontal receive and send drains before exposing y or entering
another collective. Existing variable-offset u16 row-payload sends require fresh
review; the native192 compensated source has offset-zero row scratch helpers that
can be ported explicitly. Allocate both R-word scratch arrays if that repair is
used; do not count them as free or assume the older fullwater path is already safe.

For Kahan H, retain the proved gather/carry/return structure but change all extents:

- Gather q_column[75] from25 three-word chunks. Seen mask is25 bits
  (`0x01ffffff`), legal chunk low offsets0,3,...72. Preserve four RX buffers and
  both physical north/south reset completions. Q_READY is an additional paid
  protocol collective, never one of the mathematical projection/statistic phases.
  The inherited distribution injects1,920 three-word chunks and delivers24,000
  remote chunks (72,000 payload word-hops), excluding switch/reset controls;
  injection and delivery are different counts, not additive traffic estimates.
- Carry one241-word packet east: tag,120 sums,120 corrections. Start(+0,+0) atx0,
  process CSC columns ascending at each block, pass empty rows bitwise unchanged,
  finish atx39. There are40 sequential block stages per row band,25 bands.
- Return one121-word packet west: tag plus120 final sums. Each owner extracts
  rows3*x..3*x+2. Return sum only. East RX callback precedes arithmetic; east TX
  callback alone allows west RX into the same241-word buffer; west TX callback
  precedes local completion. No product buffer is needed.
- There are975 adjacent east and975 west messages:
  975*241=234,975 east application words,975*121=117,975 west words, totaling
  352,950 including1,950 tags. Vertical gathering/MP/control are additional.
- The original tag `(nonce<<16)|(kind<<12)|(y<<8)|x` is invalid at y>=16 because
  row bits overlap kind. Use `(nonce<<16)|(kind<<10)|(40*y+x)` with source owner
  in10 bits, kind1/2 for east/west; unused bits must remain zero.

After either H path, first-safe H_DONE aggregates one completion per PE and a
boolean error contribution, then permits solver arithmetic. No local-only failure
may cause neighbors to enter different collectives. This adds five protocol
collectives per ordinary H (INIT,three permutation barriers,H_DONE), six per Kahan
H with Q_READY, beyond mathematical SUMs and solve-level PRECHECK/READY/DONE.
Do not multiply nonce by unbounded error counters in FP32 receipts: use error0/1
for exact1000-PE counts;1000*nonce<=401,000 is exactly representable.

## Queue, task and DSR ownership

This is a source allocation proposal, not an emitted-resource certificate.
Memcpy IQ/OQ0 remains reserved; no new free queue is assumed.

| Role | Queues / colors | DSRs and tasks |
|---|---|---|
| MP permutation | IQ2/OQ7, message bank14 | Internal allocation SDK-owned; task22 completion hook; exclusive phase |
| Common SUM/MAX | IQ3/OQ6,color7 | dest/src0/src1 DSR1; tasks8,9,22,23 |
| Vertical receives | IQ4/IQ5,colors1/2 | src1 DSR4/1; dest DSR6/5; tasks15,16,25,26 |
| Vertical sends | OQ2/OQ3,colors1/2 | dest DSR2/3; src1 DSR3/2; tasks13,14 |
| Native compute/init | no additional queue | tasks10,11,12,24; ordinary scalar lowering still needs inspection |
| East carry receive (from west) | IQ6,parity-bound color | src1 DSR6,dest DSR4; task18 |
| East send | OQ5,color3 even-source/color5 odd-source | dest DSR3,src1 DSR2,UT3; task20 |
| West return receive (from east) | IQ7,parity-bound color | src1 DSR7,dest DSR1; task17 |
| West send | OQ4,color6 even-source/color4 odd-source | dest DSR2,src1 DSR3,UT2; task19 |
| Explicit solver/Kahan scalar helpers | none | dest DSR2,src0 DSR1,src1 DSR3; only in quiescent local phases |

The ordinary horizontal trains use these same directional queues/DSRs with their
own double-buffer state. Do not invoke explicit helper DSRs during ordinary
vertical communication: they overlap TX and RX resources. All asynchronous
descriptor views must remain valid and their buffers immutable through callback.
The future compiler gate must inspect SDK message-passing/memcpy allocations,
register use, code/stack and generated auxiliaries; source-level disjoint queue
numbers and the old35,952-byte image endpoint do not prove full-solver fit.

## Resident arrays and scratch budget

Keep persistent solver vectors row-owned. No CPU-model Kahan group arrays or
whole checkpoint vector histories are needed by the recurrence. This first-pass
budget does not overlay ordinary and Kahan scratch; potential overlay needs a
separate lifetime proof, especially when both modes become reachable.

| Named storage per PE | Bytes | Lifetime / required semantics |
|---|---:|---|
| mat_vals[M],mat_rows[M]; three column u16 arrays[C] |6M+6C|Immutable matrix |
| y_rows_init[R],three u16 local counts |2R+6|Immutable metadata |
| x_tx[3],four vertical RX[3] |60|H-call transport; TX is distinct from solver source |
| Ordinary N/S/E/W partial values+row arrays[R] |24R|Four sets; N/S storage reused by existing horizontal double buffers |
| y_local[3] |12|Ordinary Hp or Kahan Hq, consumed before next H |
| Two optional-for-repair row scratch u16[R] |4R|Independent west/east row TX lifetimes |
| Native len/offset arrays; ctrl arrays; dummy; existing three timestamps |58|24+12+4+18; other scalar/descriptor state still extra |
| q_column[75],hq_packet[241] |1,264|Kahan only; west uses first121 words |
| Arithmetic left/right/result[1] |12|Shared synchronous helper snapshots |
| MP tx[4],rx[4] |32|Separate buffers across3 phases |
| chi[3],B[3] |24|Per-frame immutable; w may alias B only after exact w=B verification |
| q[3],r[3],p[3],z[3] |48|Resident iteration state |
| local_tmp[3] |12|Br during precondition, then checkpoint/scalar scratch; nonoverlapping uses |
| scalar_state[16]f32 |64|den,d,rho,newrho,alpha,beta,means,norm/eta,charge/L1/xi,guards |
| math_work[3],local_terms[3],control[3] |36|Math versus protocol buffers distinct |
| solver_status[32],H_status[32]u32 |256|Nonce,phase,armed bits,counts,error latch; proposed bounded envelope |
| solve t0/t1 u16[3] each + exported u32[6] |36|Same-root complete interval; no cross-PE subtraction |

With row-scratch repair and the proposed status envelopes this named subtotal is
`6M+6C+30R+1920` bytes/PE. This is **not total memory**: pointers, bool/scalar train
state, DSD storage, common-AR state/control/timestamp arrays, MP/memcpy imported
state, code, alignment, stack/spills, audit records and generated SDK auxiliaries
are additional. The exact source memory helper omits these too. Keep w[3]
separately(+12B) unless the alias is explicitly verified. Do not transfer the old
Neumaier correction/owner-arrival diagnostics into a fresh combined module; if
retained, count their emitted allocation rather than assume dead-code elimination.

Specifically, the ordinary source also retains eight two-element bool arrays:
rx_north/south_buf_free/ready, tx_west/east_buf_ready and rx_east/west_buf_avail.
Their storage/alignment and the many scalar cursors/flags need compiler accounting.
The common AR has explicit state_seq[10]i16, tscRefBuffer[3]u16, dummy[1]i16,
ctrl_11[1]u32 and teardown_buf[1]u32:36 further named bytes before descriptors,
scalar state and imports. They are excluded from the1920 constant above, not
claimed free. A complete source/ELF census must include both these lists.

Checkpoint state can reuse y_local and r: after q's two projections and a fresh
Kahan Hq, form Hq+chi and project twice, then store its negation into r. On failed
nonterminal check this is the required replacement; on acceptance/cap no old
recursive r is needed by further recurrence. Compute/cache den from twice-
projected chi once at setup. Precondition z=B*r-B*sum(B*r)/sum(B), with d=sum(B)
cached; compute rho=r dot z before updating p. Hp may be projected in place only
after the separately required p dot Hp positivity guard has been evaluated.

Diagnostics are a real fit constraint. Storing every potential H output alone
costs401*3*4=4,812B/PE; all240-word prefixes per checkpoint would cost192,960B/PE
and cannot fit. Unbounded Python-style trace accumulation is not a resident plan.
Freeze an explicit bounded audit schema before compilation: endpoint/current-state
arrays plus a bounded scalar/event ledger, and either budget selected per-H
outputs or use documented paid safe-point readback pages. Host may drain/ack a
page, never supply a new iterate or acceptance decision. If paging is used, it is
an instrumented integration test and its host/control pauses cannot be hidden
from an accepted-solve latency claim. No full trace/total-fit claim is made here.

## Full solver mathematical sequence and stop conditions

Setup computes b=-P(P(chi)), den=sqrt(sum(b*b)), d=sum(B). Initial q=+0 still pays
two charge projections, Kahan Hq and fresh gate. Each update twice-projects p,
computes ordinary Hp, checks p dot Hp, forms PHp, checks p dot PHp, updates q/r,
twice-projects r and computes recursive eta. Check at PERIOD16, recursive candidate
or update200. Each checkpoint freshly twice-projects q, computes Kahan Hq, forms
and twice-projects Hq+chi, then evaluates num/den and neutrality. Accept before
cap; failed nonterminal checks replace r, re-precondition and set p=z. Otherwise
compute beta=newrho/rho and p=z+beta*p. Preserve both distinct curvature guards;
packing cannot replace p dot PHp with p dot Hp.

For each local mathematical sum use a +0-seeded ascending fold over its three
owned words. Common40x25 AR seeds x39 then adds x0..38, and final root seeds y24
then adds y0..23. All columns physically reduce:1,935 fabric additions per scalar
lane,999 in the final root dependency. This differs from both NumPy and8x8 scalar
association. Both mean passes are dependent and cannot collapse. Apply the same
available-value packing to future comparison arms; count protocol collectives
separately. Do not cache an Hq across any change of q.

Local numeric guards must join a common error decision before any solver branch
changes the collective schedule. Pack error bits only where a packet lane and
the preserved guard precedence permit it; otherwise pay an additional MAX/SUM
guard collective. The five/six per-H protocol counts above are not a count of
all solve-level guards or mathematical reductions.

Before implementation/compile: resolve native scalar and ordinary-H arithmetic,
current-frame capacities, full resource/lifetime accounting and bounded audit
storage. Before scientific execution: qualify compiler images and the complete
1000-owner protocol; freeze single-solve limits and independent endpoint gates.
Stop on unsupported indices/domain, missing/duplicate packets, unsafe callback
state, storage/resource failure, numerical breakdown, first accepted checkpoint
or cap. Preserve failures; no automatic tolerance/policy/geometry tuning.

This closes a source-design question only. The old192 principal Hq and8x8 scalar
clocks cannot price the new matrix,40-stage carry, permutation, ordinary solver
work or changed iteration count. One eventually accepted resident solve would be
an integration milestone, not a performance advantage over the reliable auxiliary
or linear-q controls and not a physical-WSE result.
