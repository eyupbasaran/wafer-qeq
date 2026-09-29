# Native memory and lifetime map — source-backed, not a fit certificate

ABI30 policy1 CHO parent, width5×height7, three vector rows per PE. Exact source
identities are in `SOURCES.json`. Sizes below are declared payload bytes before
alignment, compiler-generated storage, code, stack or hidden library state.
They are **not** a sum predicting final ELF memory.

## 1. Preserved linked fact and exclusions

`selective_admission_v1/actual-selective-v1/static-audit.json` independently
reports35 compute images,315 initialized matrix objects, max low-memory and
load ends43,264B, with1024B reserved below physical49,152B. Thus the retained
static admissible limit is48,128B and old-image headroom is4,864B. Every changed
frame/policy/factor image needs new admission. Non-compute/auxiliary images
must remain in the closed inventory.

The old full3000 dense estimate of1,182B and old factor CSR maximum610B belong
to a different matrix/factor/geometry and data-only model. Neither is a CHO
factor allocation. Even an exact new CHO CSR count omits factor code, staging,
mapping tables, route descriptors, task tables, stack, alignment and exports.

## 2. Actual source payloads and live ranges

| Buffer family / owner | Declared CHO payload | Live interval and no-alias requirement |
| --- | ---: | --- |
| kernel H `mat_vals_buf`, `mat_rows_buf` |294×4 +294×2 =1764B| Compile-initialized; read by every Hp/Hq; preserve through final static readback. |
| H `mat_col_idx/loc/len`, `y_rows_init`, three count words |3×21×2 +15×2 +3×2 =162B| Immutable H structure throughout solve/readback. All H initializers total1926B/PE capacity. |
| kernel `pilot_input_bits` |6×4=24B| chi/B inputs live throughout; B may be retained for matched contract/diagnostics even in FSAI. |
| `pilot_q,r,p,z,v` |5×3×4=60B| q persistent; r through precondition/rho; p through next p update and Hp/alpha; z through rho/p update; v through projected-H update and terminal diagnostics. |
| `pilot_live` |4×4=16B| den,d,rho,alpha across appropriate scalar phases; d and norm persist. |
| `pilot_status,vectors,snapshots,scalars` |96+48+48+48=240B| Cumulative/status/witness evidence; do not reuse merely because an epoch finishes. |
| `pilot_time`, `pilot_clock`, scalar aa/ab/ac |12+6+12=30B| Timestamp/scalar helper storage; phase ordered; preserve terminal timestamps. |
| kernel `row_input_bits`, `x_tx_buf`, `y_local_buf` |12+12+12=36B| H row operand, transposed train input, output: live until H complete and operand/result census joins. Not factor input cache by default. |
| transpose RX/TX buffers |2×4×4=32B| MP send/receive armed until exactly-once callback; RX packet retained as last-H evidence. |
| transpose status/init/phase arrays |48+12+36=96B| Last-H transpose proof through readback; mutating for factors would require separate exports/semantics. |
| common `collective` |3×4=12B| Allreduce from launch to callback; factor sends may not overlap it or overwrite its data. |
| wrapper/bridge status and timing |Several declared arrays in kernel| Active/root/last-epoch evidence; preserve counters and timestamp scope. Do not infer scratch from inactive flag alone. |
| native N/S double train buffers |4×3×4=48B| Arrival, compute and forward can overlap; buffer free/ready state controls release. |
| native N/S partial vals/rows |2×(15×4+15×2)=180B| Used through N/S compute and horizontal reduction; not available at a mere local compute callback. |
| native N/S and owner corrections |2×15×4+3×4=132B| Required by every Hq, reset each H even ordinary Hp; cannot delete because policy1 uses cheap Hp. |
| native W/E vals/rows |2×(15×4+15×2)=180B| Double-buffer views and asynchronous TX/RX share these arrays; preserve until train drain. |
| native `hq_packet` |31×4=124B| Retained ordered-carry scratch, reset/check/status interactions remain in parent. Pruning/aliasing is a separate source change. |
| native `arith_left/right/result` |3×4=12B| Explicit scalar DSR arithmetic helper; shared DSR lifetime needs proof before factor reuse. |
| `q_column_bits`, `output_bits`, `native_status`, `arith_status` |84+12+96+32=224B| Physical0 leaves q-column poison; output/status/selector observations are audited. Not free memory. |

The table deliberately does not compute a “total known bytes then spare bytes”
prediction: compiler/link maps are authoritative for the old binary, and new
actual link maps are necessary for a modified one.

## 3. Factor data layout to cost after root releases G

For owner o storing rows3o..3o+2, define `ng[o]`, `nt[o]` as stored coefficients
of G/GT, `rg[o]`, `rt[o]` as distinct remote input indices. Hypothetical local
CSR with f32 coefficients and u16 global IDs/row pointers needs
`6*(ng+nt)+16` bytes for both factors' three rows and two four-entry rowptrs.
This is a **packed data model**, not the actual compiler allocation. Coefficient
offsets, zero storage and dtype bounds must be checked; a different structure
must be separately priced.

Additional conservative data categories (before alignment):

- separate persistent `factor_w[3]`:12B;
- separate `factor_middle[3]`:12B, live throughout GT distribution;
- receive values `4*max(rg,rt)` only if G and GT exchanges are fully serialized;
- optional receive global IDs `2*max(rg,rt)`;
- factor input/output/status/tag/phase/per-owner schedule storage, send/RX
  buffers, completion flags, mapping arrays and audit witnesses: **not yet known**.

Do not subtract existing buffers until an actual future implementation proves
an alias. A capacity model based on deduplicated needs does not automatically
provide the runtime lookup map required to index them.

## 4. Phase-by-phase proposed liveness (design, not code)

| Stage | Must stay live | Possible reuse only after proof |
| --- | --- | --- |
| setup G*1 | factor, original input identities, constant ones | Receive cache has no previous epoch readers. |
| setup GT*middle | factor_middle, factor, receive cache | G receive cache may be reset only after G row arithmetic and all sends drain. |
| copy w and SUM(w) | persistent w, denominator result, collective | middle/cache can be released after GT output copied and pending packets drained. |
| G*r | r,q,p,old rho, factor, new middle | z destination may be reused; do not overwrite r or live p. |
| GT*middle | r, middle,q,p, factor | Same receive cache can change meaning only with fresh factor-kind/epoch and completed prior callbacks. |
| SUM(y), z=y-w*c | r,y,w,d,collective | y-to-z in place is plausible after SUM(y) completes; not proven by this table. |
| DOT(r,z), update p | r,z,p,old rho | middle/cache dead only if no pending GT send/receive; z consumed into p before reuse. |
| Hp/update | q,r,p,v; H native and transpose buffers | Factor caches idle, but w/factors remain persistent; do not run factor and H together. |
| Hq/checkpoint | q,H operand, fresh residual,v; all H buffers | Factor scratch remains idle until the full H callback returns wrapper IDLE. |
| terminal | q/status/witnesses; factor/H identity if read back | No further alias that destroys required readback. |

Root common timestamp begins before the charged cold bridge/controller work
and ends before final broadcast tail. New setup-w and factor dispatch must
occur inside the same declared bracket for both arms. Factor construction and
host upload/setup remain separately reported; preinitialized factor data is
not cost-free merely because compilation placed it in an ELF.

## 5. Blocking questions before a future compile proposal

1. Exact CHO ng/nt/remote cache and index maps from saved G, no Water substitution.
2. Which new factor fields are truly persistent, which may alias, and at which
   callback is every last reader/async send proven complete?
3. Where are new schedule metadata and routing-library internal buffers placed?
4. Does changing source exceed code, task-table, .data/.bss/load/stack limits
   even if this packed data estimate fits?
5. Does common control include the same dispatcher/readback/timing burden, with
   unchanged Hq correction storage and existing immutable proof fields?

Until resolved: no linked-fit claim and no native launch.
