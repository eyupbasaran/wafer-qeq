# Scalar versus descriptor packing: interpretation before DSD outcome

The scalar final audit SHA is `2666390be80587f2a9317eb4c0aafc36c6c26b62b3d967e7e2ccb70f0670bea8`. An independent read-only check rehashed every extraction input, joined the runtime receipt and ACK, decoded all350 raw MEMCPY16 timestamp arrays, and reproduced all14 reported segment sums. It did not run the microkernel or repeat its numerical oracle. The scalar outcome note's cycle ranges are correct.

For RHS1, local packing segments cost567,020–768,574 cycles. The sum of all measured segments is1,340,545–1,509,840 cycles. Packing accounts for42.3–50.9% of that sum; validation and reset account for the rest. This sum still omits host transfers, gaps between timestamps, completion handling outside the clock pairs, and all network/SpMV/solver work. It is not total entry elapsed time.

## Fair comparison

Both versions use the same14 cases, source bands, packet/compact word oracle, maximum-RHS2 stride and350 entries. The descriptor fixture retains the exact scalar inputs. One uniform834-descriptor capacity adds5112 declared bytes per PE before code, alignment and DSD overhead. A one-PE fit cannot establish production operator or solver fit.

The unchanged metadata interval contains configuration/mask/rank checks, row finite/poison checks, and per-step unused receive-tail poison scans. DSD additionally validates every descriptor's ordered pair map and unused descriptor padding inside begin-case metadata. Reset intervals still poison packet/compact buffers and clear validity. Copy intervals still contain finite, duplicate-validity and slot checks plus validity updates. The DSD path adds run bounds and DSR setup while replacing mask scans/scalar copies. It prevalidates each compact-store run before writing; error side effects differ, although accepted-output semantics are held fixed.

`compare.py` reports processing and the sum of every measured segment separately for every case. It rejects missing/reordered cases, mismatched audited output work, invalid clock slots and incorrect cost totals. It requires a closed independently qualified native DSD result and exact input/receipt/ACK joins before writing a comparison. No dense ratio, setup amortization or production speedup is inferred.

## Decision and scientific value

A DSD processing win with a larger measured-segment sum is evidence that the copy mechanism improved while the checked implementation became more expensive. Report both. A win in both is useful engineering evidence for a retained-check implementation; it still needs a concurrent integrated operator, corrected dense baseline, full linked-memory budget and accepted solve before an application-performance claim.

The validation policy materially affects absolute costs. Immutable mask/descriptor validation could be paid once per topology and poison/reset bookkeeping could potentially be reduced in a production implementation. Those are separate lifetime/fault-detection changes requiring matched scalar and DSD controls. Removing checks from only one arm would invalidate causal attribution. The current timings cannot predict either unchecked path or an amortization count. A hypothetical elimination of every processing cycle would reduce the current measured-segment sum by at most42.3–50.9% for RHS1; this is arithmetic headroom under frozen overhead, not a practical achievable bound after recompilation.

DSD run copying, contiguous-run encoding and geometric locality are established techniques. Even a large isolated speedup is not a novel algorithm. A credible contribution would require a validated trade-off model linking traffic, run fragmentation, complete metadata/code memory, and integrated communication time across held-out mappings/problems, plus accuracy and accepted-solve cost. The present14 owners are metadata-selected diagnostics from one system, not independent chemistry or a statistical benchmark population. The historical dense clock also has the disclosed microthread-allocation hazard, so it remains provisional triage.

Stop promoting a speed-first packing path if the complete checked local segments regress broadly, or if full operator memory/corrected concurrent integration fails. A negative result is still informative: fewer communicated words alone did not make this particular packing implementation cheap. It does not show that sparse exchange is inherently slow or impossible.
