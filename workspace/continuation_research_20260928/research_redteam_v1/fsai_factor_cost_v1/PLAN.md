# One fixed offline factor communication/capacity analysis

28 September2026, prepared around15:15UTC; experiment window ends21:00UTC.
This is read-only analysis of the already pinned factor and mapping, with fresh
local outputs. No matrix solve, factor change, native model, simulator, compiler,
network operation, pattern search or runtime prediction is authorized.

Use exactly factors.npz SHA256
be0b1a6060a02be0d4116ddf27e786997d0ab65cbb0ffdc356c0288836afc1c0.
The authenticated geometric plan fixes3000rows, three consecutive permuted rows
per owner,40columns x25rows. Owner i=floor(row/3), coordinate(i%40,floor(i/40)).
Use the fixed G32 stored CSR and its exact transpose. Include every stored entry,
even if zero, because the fixed row routine executes them; report zero counts.

For EACH factor compute per-destination-PE distinct remote vector entries,
remote source owners, and source-owner fanout/word deliveries. Collapse repeated
uses of a vector entry among a PE's three rows: this is a gather-once logical
demand, not an already implemented transport. Record totals, median, maxima and
per-PE arrays; G and G^T input vectors differ, so their exchanges cannot merge.

Report minimal logical receive payload under that ordinary uncoded gather
model (4bytes per required unique remote FP32 entry), not physical network
traffic. Record Manhattan source-to-destination distances for independent
unicasts as a topology descriptor; shared multicast paths, scheduling, startup,
backpressure and reductions prevent turning this into a cycle forecast.

Compute actual combined per-PE coefficient/pointer storage (6bytes per f32/u16
pair plus16bytes CSR pointers), peak single-factor receive cache, and a clearly
itemized tentative memory scenario: factor CSR + one reusable receive cache +
three intermediate words + three persistent w words. If compact receive slots
also retain global u16 source IDs, add2bytes per receive slot. Report remaining
margin against the existing dense linked46000B and48128B reserved limit, while
stating that code, descriptors, send staging, stack/alignment and transport state
are UNKNOWN. A positive data-only margin does not prove fit. Full-gather reuse
may use existing buffers but retains its communication cost.

Cost sensitivity only: using the retained dense exchange unchanged, each of the
24factor products would incur an185,476cycle full-vector distribution, totaling
4,451,424cycles before factor math/synchronization. This is a conditional reuse
scenario, not measured FSAI cycles. The strongest accurate SDK two-H control is
715,586cycles with matched boundaries; no linear extrapolation establishes a
full-solve result. Equally optimized selective accuracy and own-history cubic
prediction are mandatory eventual baselines.

Decision: complete this static accounting in <=60s local wall; do not spend the
remaining roughly5h45m implementing a new factor transport on the strength of
graph metrics alone. The14H FP32 and21H FP64 admission failures remain. Native
work would need a separately reviewed whole-operation budget, linked all-PE fit,
arithmetic/transport qualification and accepted complete-solve cost. Otherwise
retain the numerical result as a credible next-window hypothesis.
