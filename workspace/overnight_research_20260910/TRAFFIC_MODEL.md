# Communication model for the full-water matrix

## The current row-halo layout has a substantial traffic disadvantage

For the exact same 3000-row H32 matrix and 40-by-25 PE rectangle, the current row-halo implementation requires approximately **7.31 times the numerical-value hops** of the native SDK-derived 2-D decomposition under the stated routing model. Including the SDK's required row-owner-to-input permutation reduces that factor to **7.03**. The row-halo implementation also sends an application tag per paired value and a header per small peer packet, and uses 20 global phase barriers.

These are source-derived traffic estimates, not measured cycles, physical link utilization or a speedup. They are sufficient reason to prioritize a competent native baseline before further optimization of the current transport. A correctness PASS for the new halo backend would establish useful implementation capability; it would not establish an efficient decomposition.

## Comparison basis and units

Both cases use all 1,259,866 entries of the exact source matrix after the same once-only FP32 quantization, with unchanged deterministic FP32 vectors s and t. The matrix is one frozen source frame, not a workload-family result. The native implementation is the disclosed SDK-derived WSE3 port, not untouched stock SDK code.

A **logical remote value** means a numerical scalar delivered to a distinct remote consumer; it is not the number of globally distinct vector indices. A **value-hop** means one FP32 numerical value crossing one cardinal mesh link. Custom unicast routes are assigned Manhattan distance `|xs-xd|+|ys-yd|`. This is a shortest-path model, not a trace-verified route. SDK vertical multicast forwarding and horizontal neighbor forwarding use the routes explicitly declared in its source. Injection counts and hop counts remain separate.

The primary arithmetic comparison is one s,t pair. The current custom diagnostic additionally computes both split-order and direct-CSR products using the same received halo. The current native correctness check runs s,t,s,t. Neither whole diagnostic run is directly timing-equivalent to the other; the traffic numbers below normalize to one pair or explicitly to one RHS.

## Row ownership creates many long unicast subscriptions

The custom backend owns three complete consecutive rows per PE. Its frozen sparse descriptors contain:

- 548,660 unique remote vector subscriptions per RHS, or 548.66 per PE on average.
- 236,136 directed peer packets per paired exchange. Each packet carries one to three entries, with each entry containing a 32-bit epoch/slot tag and the two FP32 values.
- 11,747,679 subscription-weighted Manhattan hops per RHS and 5,069,118 packet-weighted Manhattan hops.

Therefore one paired exchange injects `3×548,660 + 236,136 = 1,882,116` 32-bit application/header words, or 7,528,464 bytes. Its modeled link traffic is:

`FP32 numerical values: 2×11,747,679 = 23,495,358 value-hops`

`application tags: 11,747,679 word-hops`

`MP headers: 5,069,118 word-hops`

`numerical values + tags + headers: 40,312,155 32-bit word-hops`

The authenticated MP helper emits one header wavelet per complete fixed-length message. The fixed-length path emits no separate application end-of-message control wavelet. Hardware flow-control/framing and the collective protocol are excluded. The large tag cost belongs to this correctness-oriented protocol; it is not an unavoidable cost of every selective-halo algorithm.

The row-halo traffic is sparse relative to full global-vector delivery, but that is a weak baseline. Each PE requests about 18.3% of the 2997 nonowned vector entries. A standard 2-D decomposition can exploit much more reuse of each delivered vector value across local matrix rows.

## Native 2-D ownership trades vector replication for sparse partial outputs

Each native PE owns a 120-row by 75-column matrix block. Its three local input values join north-going and south-going trains. Router forwarding delivers the 75-value column-block vector to all 25 PEs in that column. Each input value traverses the 24-link vertical chain once in total, split above and below its source. Counting every receiver's source-to-receiver distance separately would incorrectly count multicast prefixes repeatedly.

Thus vertical numerical traffic is exactly `3000×24 = 72,000 value-hops/RHS` under the declared source routes. Of those deliveries, 71,487 correspond to structurally active remote block columns in the fixture; the protocol forwards the full vector segments regardless.

The source computes each block's local partial output, merges its own north/south accumulators, then sends sparse row-index/value pairs toward each row's output owner. **Intermediate PEs remove and accumulate the values destined for themselves and forward the remaining values. They do not combine different source blocks' partials into one running in-network sum before the destination.** The model retains that forwarding cost.

The exact native sparse row lists contain 115,163 block partial entries; 112,295 go to another PE. Weighting each by the horizontal distance to its output owner gives:

`horizontal partial numerical values: 1,534,757 value-hops/RHS`

`horizontal row indices: 1,534,757 16-bit element-hops/RHS`

`horizontal coach lengths: 25×40×39 = 39,000 16-bit element-hops/RHS`

The length count follows the fixed east/west transmit counts and includes empty forwarded coaches. A length, then row indices, then FP32 values are transmitted by distinct source operations. This note does not assume that two `mov16` elements occupy one physical wavelet; row/length element-hops are kept separate from 32-bit value-hops.

The north/south source explicitly emits 3,680 switch-advance control wavelets and 1,840 reset control wavelets per RHS: `2 directions ×40 columns ×23 eligible rows ×2 advance words`, and the corresponding single-word reset. These are injection counts. Their complete physical control-hop accounting is not included here. Timestamp instructions and callback/task overhead also remain outside the traffic model.

Native numerical traffic for one pair is therefore:

`2×(72,000 + 1,534,757) = 3,213,514 value-hops`

The exact ratio is `23,495,358 / 3,213,514 = 7.31142`. This compares numerical data only. It neither hides native index/length/control costs nor treats custom tag/header costs as numerical values.

## Native input redistribution is required and has a concrete cost

Number physical PEs by `r=x+40y`. A custom row owner r holds global entries `3r,3r+1,3r+2`. Their native input destination is:

`T(r) = 40×(r mod 25) + floor(r/25)`.

The inverse is `T⁻¹(r)=25×(r mod 40)+floor(r/40)`. Exactly four owners are fixed points, so 996 owners, or **2988 values per RHS**, must move. Under the same Manhattan payload-distance convention:

`3×Σr [|r mod 40 - floor(r/25)| + |floor(r/40) - r mod 25|] = 63,816 value-hops/RHS`.

Native output ownership already matches the custom contiguous-row ownership. A row-resident Krylov solver would therefore need row-to-native-input redistribution for each new SpMV input. It must be implemented and timed, or its absence must be explicit. Current host-prepared native inputs do not measure that cost. One pair requires 5976 relocated numerical values and 127,632 modeled payload hops, plus an as-yet-unspecified transport's metadata/synchronization.

Including that payload cost gives the exact ratio `23,495,358 / (3,213,514 +127,632) = 7.03213`. Redistribution matters, but its payload-distance cost does not erase the current row-halo disadvantage on this fixture. That statement is still not a complete runtime comparison.

## Twenty global phase barriers are a credible additional handicap

The bit-cut transport has `2ceil(log2(1000))=20` phases, one global three-scalar collective after every phase, and another collective for initial configuration. These are transport-control barriers, separate from any future PCG dot-product reductions. Every phase waits for its slowest participating endpoint, including phases with very little remaining traffic.

Across the frozen descriptors, the maximum number of sequential send/receive packet completions needed at one endpoint in each phase is:

`227,227,122,122,68,68,30,30,19,19,11,11,6,6,4,4,2,2,1,1`.

Their sum is 980 packet-completion stages along the phase-by-phase maximum-endpoint model. This is a schedule-depth diagnostic, not 980 cycles and not a latency measurement. It excludes route congestion, packet length differences and collective time. The SDK source uses pipelined vertical trains and horizontal forwarding rather than the custom global bit-cut barriers; it still has local state dependencies and completion overhead.

The barriers are an obvious architectural cost to investigate. The current evidence does not establish what fraction of elapsed time they consume. Removing them would require a new progress-safe protocol and new qualification; it would not remove the ownership-driven payload-hop gap by itself.

## Measure the baseline before choosing a new transport

The next fair gate is successful native full-matrix correctness and reset reuse, followed by a bounded simulator timing experiment with a matched production workload:

1. Compare one paired custom product with two native scalar products using the same H32, vectors and output requirements. Remove or separately measure custom direct-CSR diagnostic duplication, validation scans and extra readbacks.
2. Measure resident kernel intervals and host transfer/setup separately. Add and validate native row-to-input redistribution for a solver-oriented comparison; report its time explicitly.
3. Separate local arithmetic, input exchange, partial-output forwarding, barrier/control, and reset costs with a declared measurement method. Use only qualified cycle counters or bounded instrumentation; no unbounded trace regeneration.
4. Before a transport advantage claim, compare a paired native variant or a single-RHS custom control, so batching benefits are not misattributed to decomposition.

If the native baseline is already substantially better, the research question should address decomposition, data placement and resident solver costs. Continuing to tune the current selective transport without that comparison would be difficult to justify. Remaining questions include the effect of reordering, rows per PE, other matrix families and full Krylov convergence/cost. This one source frame cannot settle those questions.

## Source and calculation record

All counts above were computed read-only from the frozen input arrays; no SDK traces, scientific timing or new remote run were accessed for this model. Exact source identities are already recorded in the corresponding manifests:

- `water_spmv_v1/host/evidence-v1/arrays.npz`, SHA-256 `33b104fa435d8c75d1be2eefd0adda7bb722a86aab8e8a5d5139fa990c5c39a9`: active send peers/group pointers, configs and phase counts. Unpack low/high u16 lanes, then sum `(group_ptr[j+1]-group_ptr[j])×Manhattan(owner,peer)` for entry hops and `Manhattan(owner,peer)` for header hops.
- `sdk_baseline_v1/host/evidence-v1/arrays.npz`, SHA-256 `165f7744a9caa7070a1bd985b3c4cb632e06d5de36c2d1b44646ddae8bc4a0f0`: for each block (x,y), take the first `local_nnz_rows` entries of `y_rows_init_buf`; each partial's output column is `row//3`, so sum `abs(row//3-x)`. Active `mat_col_idx_buf` values with `col//3 != y` give useful remote native input deliveries.
- Shared original source CSR SHA-256 `7b1213b781b8ae0104948ae60b1c346088d5784c0260fbe31eff9a113c945236`; both fixture manifests authenticate the same H32 representation.
- Custom `water_spmv_v1/device/pe_halo.csl`, SHA-256 `fe6d77d21cf323e40aeb0c7df0c8c0bbffa02cf0cf91dc47cf57d86e3d9682a2`: phase formula at line124, phase barrier at313, packet construction at330, initial collective at505.
- SDK-derived `sdk_baseline_v1/source/benchmarks/spmv-hypersparse/src/hypersparse_spmv/pe.csl`, SHA-256 `1a33831a523b7fe9346196cc84c1221acf3639bb3cba8211e9b77efe82891472`: local multiplication at601, local north/south merge and directional split at747, owner extraction/remaining-packet forwarding at852/890, transmit operations at1238/1272/1306/1426, fixed coach counts at1769/1773 and vertical route fanout at1916/1944.
- Authenticated installed `halo_transport_prototype_20260909/v1/compiler-inspection-v1/001-message_passing.csl`: one synchronous header plus fixed-length async payload; its identity is in that inspection's inventory. The adjacent `002-internal.csl` configures MP routing resources but does not itself provide an independently verified end-to-end route trace.

The technical-report checklist was used for metric definitions, an explicit model section, nearby limitations and decision-oriented follow-up. The requested Markdown note is the sole artifact. Formulae and exact counts replace a chart here because unlike-unit metadata must not appear as a misleading total-bandwidth bar. Methods/source notes are included because this task specifically requests an auditable analytical model.
