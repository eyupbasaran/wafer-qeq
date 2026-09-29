# Architecture review: accuracy-aware native checkpoints

10 September 2026. Bounded read-only review of preserved source, accepted simulator audits and five primary references. No numerical evaluation, source run, compilation, simulator or SSH operation was performed. The saved-charge precision diagnostic in this directory was still prospective when this note was written.

## Decision

The strongest implementable question is:

**Can a streaming, accuracy-budgeted checkpoint retain the native 2D sparse transport and reduce total simulator cycles to an independently accepted solution compared with a competent uniformly compensated checkpoint?**

This is a candidate question, with no established novel contribution. The potential method is a compositional error/cost model that assigns extra arithmetic to particular row partials and reduction stages under per-PE SRAM and critical-path constraints. A successful contribution must explain when the selected partition changes attainable accuracy and the cheapest accepted solve, predict that tradeoff on held-out inputs, and implement the decision without access to the true error. Simply porting Kahan, choosing pairwise summation, using residual replacement, or searching known settings is insufficient.

First establish the uniform streaming-compensation control. It requires a much smaller native change than retaining every row's products for a prescribed tree. If it already meets the accuracy target with low cost, an elaborate selective policy may have little value.

## What the actual architecture does

The qualified native inner module is `overnight_research_20260910/native192_rowowned_timing_v1/source/benchmarks/spmv-hypersparse/src/hypersparse_spmv/pe.csl`, SHA-256 `c9cef25b25d00da9a74dc1a095ae46d77167fa362779276185fabf34ab0057f3`.

- Lines 614–666 accumulate products into separate north/south sparse partial arrays while three-value input trains pass through. North and south traverse their column portions in opposite directions.
- Lines 1547–1568 select which directional accumulator receives the local input contribution, depending on train completion. Lines 1592–1654 release input buffers after their local work. Extra arithmetic can therefore delay buffer reuse and change transport progress.
- Lines 761–797 combine north/south partials and place each combined value in the appropriate output or horizontal train. Lines 865–937 add received partials into the final three owner values. Two directional streams can interleave.
- Lines 813–855 send a local horizontal coach before forwarding subsequent coaches; the transmit/receive state machines preserve per-direction ordering and send even zero-length headers. **Source-column identity may be inferable from per-direction coach ordinal.** This is a source-derived hypothesis requiring a bounded replay and explicit empty-coach proof. Do not assume new per-value origin tags are mandatory, or assume the inference already qualified.

The [pinned SDK source](https://raw.githubusercontent.com/Cerebras/sdk-examples/06ffd5961e8d35b6324e0ebf6595fe4a5a87c2e1/benchmarks/spmv-hypersparse/src/hypersparse_spmv/pe.csl) supplies the general streaming/block-distribution mechanism. Our measured variant includes disclosed WSE-3/reset/row-scratch adaptations; it is not an untouched stock binary.

By contrast, `overnight_research_20260910/native_checkpoint_association_v1/model.py` retains complete row terms for minimum-width local trees and combines 40 column-block partials in a fixed tree padded to 64. That NumPy model is neither the native association nor a drop-in CSL implementation. `r1_1000_policy_v1/core.py:85` still uses NumPy FP32 global sums, while its association changes are confined to checkpoint products at lines 131–142. Its logical reduction counts do not characterize native AllReduce arithmetic or latency.

## Practical implementations and their costs

**Uniform streaming compensation:** Keep existing matrix/input movement and one-value partial payloads. Add a compensation value beside each north/south partial and beside each owner output, and define exactly how the two local directional results are combined. Owner-only compensation cannot recover terms already lost locally. Local-only compensation does not control the final owner reduction. Complete-row CPU Kahan must be distinguished from this two-stage method. A chi-seeded owner accumulator is a separate checkpoint-gradient mode, with chi inserted exactly once.

At the proposed full-water geometry, two compensation arrays for at most 120 local rows plus three owner corrections have a **972-byte component floor per PE**: `4*(2*120+3)`. A fixed 120-row selection bitmap adds 16 bytes. This excludes scalar state, instructions, descriptors, alignment, stack and solver state; it is not compiled-fit evidence. Keeping both high and correction terms in horizontal packets is another design, with extra payload and buffer costs. Do not silently credit it to the one-value protocol.

**Selective compensation:** A fixed mask may be derived prospectively from matrix structure or previously available state and replicated across the relevant column blocks. A dynamic row mask may require communication. An indicator computed only after an inaccurate sum finishes cannot repair discarded input terms without retained data or another pass. A row mask alone does not remove vertical vector traffic, horizontal coaches or phase completion. Uniform-capacity compensation arrays also remain allocated when only a few rows use them. The credible savings would initially be arithmetic/critical-path savings, not automatic SRAM or traffic savings.

**Prescribed local/global trees:** The saved-state audit reports a maximum local width of 64 and a largest simultaneous local-tree component allocation of 12,060 bytes per modeled PE. Serializing one row uses less tree scratch, but requires input retention or replay because native input trains are only three values long. A fixed final tree needs source-associated partial placement and completion, not arrival-order additions. These are substantive storage/scheduling changes. The full-row tree needs complete-row terms or an equivalent explicitly proved distributed algorithm; giving it native data movement for free is invalid.

The actual 192-row native row-owned timing build uses 24,624–26,320-byte compute static ends. This does not prove that a full-water kernel plus compensation and a resident solver fits. The [SDK memory/SIMD documentation](https://cerebras-sdk-docs-140.netlify.app/csl/language/appendix) also makes operand banking relevant: fitting an array does not establish its arithmetic throughput.

## Three architectural observables and bounded microtests

| Observable | Smallest useful prospective test | What it establishes |
|---|---|---|
| **Error introduced at each native accumulation stage** | Preserve the qualified native distribution and exercise fixed saved inputs with ordinary, local-only, owner-only and both-stage compensation. Retain selected local partials, final outputs and independent arithmetic references. Include repeated input changes, empty coaches and a deliberate legal callback-delay control if testing order sensitivity. | Whether local loss, directional combination or owner reduction causes the important error; whether one-value streaming compensation suffices. Cross-PE debug-log order is not a global execution order. Observer changes must be disclosed. |
| **Worst-PE resource and progress cost of accuracy** | Compile a complete small native checkpoint variant, inspect every ELF and the source/resource ledger, then measure buffer-release/completion windows using the existing causal wrapper. Compare masks with the same number of selected rows concentrated on a few PEs versus spread across the grid. | Actual static/code increment, legal task/queue/DSR coexistence and whether selective arithmetic shortens the critical path rather than only reducing aggregate operations. A static section check still does not measure stack high-water. |
| **Resident checkpoint cost under the solver interface** | Time the complete checkpoint from row-owned q through layout conversion, native Hq or seeded gradient, projection, norm/neutrality reductions, decision and completion; matrix resident, host outside the interval. Repeat changed inputs and preserve all accepted outputs and statuses. | A measured checkpoint cost that includes the controller/bound/mask/fallback work and global reductions. Combine with separately verified trajectory counts only as a labeled model until a complete resident solve is timed. |

The four-row device replay already proves explicit product-then-tree FP32 arithmetic for four fixed normal-or-zero rows, including all intermediate bits and two resets. It does not qualify native partial accumulation, compensation, subnormals or a global stopping test. Its accepted evidence is `overnight_research_20260910/device_row_tree_v1/review/actual-audit-v2/README.md`, result SHA `ab8017076e20ddf5986b8691f987d561d73619e7f5017648c64c56eaf6c9af4a`.

## Strongest discriminator and minimum native proof

The strongest discriminator is **selective versus uniform compensation on the same native transport, with the same stopping/charge-quality contract and total paid cost**. Full-row/40-block host trees remain accuracy controls. Any oracle row ranking from the current diagnostic is only an upper-bound opportunity screen. A deployable selector must use quantities available without qref or FP64 truth and include the cost of obtaining them.

Before a selective native implementation, the fixed-charge diagnostic should determine whether ordinary compensation removes the decision errors and whether error is concentrated enough to make selection plausible. A global projection or norm error can remain after every troublesome Hq row is repaired. A residual enclosure must include those stages; it does not certify maximum charge error without an appropriate verified inverse/spectral bound.

Minimum native proof is a complete compensated native checkpoint on the existing qualified 192-row/64-PE case: authenticated same operator/input ownership, explicit arithmetic contract, repeated-call correctness, all three accumulation stages covered, compiled resource audit, device projection/norm/decision and root-clock timing. This proves a mechanism at that scale. Full-water evidence then needs the actual 40-by-25 allocation, a newly proved rectangular ownership conversion, and complete numerical readback. The qualified 8-by-8 two-phase transpose is an involution; the rectangular mapping `r -> 40*(r%25)+floor(r/25)` generally is not. It cannot inherit the square protocol's proof or cost.

A final accepted-solve claim must measure the resident recurrence and its actual global reductions, checkpoint replacements and stopping behavior. Fixed-state replay cannot predict later trajectories. The strongest application test also retains conventional temporal prediction on consecutive geometries; the current evolved-geometry cold starts do not establish that result.

**Stop the selective direction** if uniform compensation is as fast within a prospectively stated useful margin; the error is diffuse; the indicator chooses almost all rows or needs truth; it can falsely accept; selector/replay/extra reductions exceed the saved work; a few overloaded PEs determine completion; the complete program fails resource limits; or the effect vanishes under ordinary warm starts. Failure of a selected policy should not trigger post-hoc threshold changes on the same held-out cases.

## Baseline and novelty burden

The existing paid-transpose native path is already the correct engineering starting point: 34,564 cycles versus 161,770–164,859 for the current custom scalar control on the same 192-row interface. These are observed implementation ratios of 4.680–4.770, including different legal FP32 arithmetic and protocol/validation costs, not a causal routing result or solver speedup. See `native192_rowowned_timing_v1/review/actual-v1/README.md`, audit `c26d00b7c79b98c781b65ad297d382484ae6eabef6e9872cb176cefdc4fc1bd2`. The custom profiler's 33,000-cycle phase window and 352–11,364-cycle per-PE arithmetic windows cannot be subtracted into a pure communication percentage; their boundaries differ. See `scalar_phase_profile_v1/review/actual-v2/README.md`.

The [HLRS v1.0 README](https://raw.githubusercontent.com/hlrs-fcg/cerebras-spmv/v1.0/README.md) explicitly pre-gathers matrix/vector pairs on the host. That is relevant external SpMV work, but its different residency contract prevents treating it as a free resident Krylov baseline.

[Luczynski, Ben-Nun, Wilson and Van Essen (2026)](https://arxiv.org/html/2607.18650v1) already jointly model code/data memory, communication and decomposition for Cerebras LULESH. Thus code-aware mapping, space-filling curves and constrained performance modeling are established architectural approaches. Its reviewed objectives do not establish the specific residual-accuracy allocation proposed here; this bounded distinction is not a novelty guarantee.

[Guo, de Sturler and Warburton (2025)](https://arxiv.org/html/2505.04155v1) adapt PCG precision using a residual-gap/tolerance indicator and discuss selector failures under unsuitable convergence behavior. Their solution, inner products, norms and scalar arithmetic use FP64, unlike our FP32-only target. This prevents claiming generic adaptive accuracy or accuracy/time-to-solution as new. Our possible contribution would need an executable spatially distributed error/cost policy with its extra traffic and memory counted, plus held-out evidence against simpler stable methods. No such contribution has yet been demonstrated.

Review verdict: **a defensible mechanism study can begin; a strong paper result is unproven**. The next implementation should buy discriminating evidence against a strong simple control, not another favorable comparison to the already slower custom transport.
