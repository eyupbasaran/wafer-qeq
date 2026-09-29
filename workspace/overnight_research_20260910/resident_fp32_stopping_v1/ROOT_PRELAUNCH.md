# Root-reviewed launch gate

2026-09-10 approximately03:28UTC. Exactly two local source cases are admitted
after the unchanged prospective plan, complete core/source handoff, final
source hashes and independent numerical/harness reviews were read by root.
No SSH or device experiment is part of this screen.

Core588df1bcf1d6f60b4be1baaa8d92432cfe79660b4a12cdb48d7e0e9799021ffe;
screen45307ebc5eaaf885d764a7db8e2e9d934c887a038be0bae51ac082515e1da398;
prepareaa51c10e682d523597a587e834e2d59cd319103091a0ae05cc1ca517b27df465.
Fifteen final core tests, five independent trace groups including13 corruption
controls and17 independent harness tests passed. The first core test invocation
had one synthetic-fixture assertion failure; it and its source are preserved.
No core or scientific policy changed to make that fixture pass.

Root prepared the solver-only bundle ONCE. Result PASS_SOLVER_ONLY_INPUT_ISOLATION,
no reference array extracted/no reference solve. Exact H32 archive retained;
only chi32, B_jacobi and w_jacobi are copied to the solver input NPZ.
Bundle manifest SHA8322ff51aefb96e3954974320bad668c263baa3adf277a0b17d6d37e3f321ed3.
Maxrow445; complete-row tree scratch2048B, not total SRAM or native2D cost.

Conservative pre-batch budget charges, each applied independently to CPU and
active wall: core test launches2s, harness test launch1s, independent trace
tests1s, parent preparation1s. Total5s. These dominate the preserved measured
receipts (preparation whole-commandwall0.665119s, processCPU0.46875s).
The new240s budget therefore has235s before batch launch; each source case
is capped at90s and full subprocess CPU is read with WindowsGetProcessTimes.
The existing source-work ledger remains757.0021424980223s before these cases.
Any later audit/test is separately charged; this is not a new900s allowance.

The first online candidate is final, even if offline validation calls it false.
Scaled-neutrality2^-24 is distinct from the oldabsolute1e-10e contract. No
earlier/later checkpoint may replace the actual returned vector. The pairwise
whole-row association has not been implemented in the preferred native2D
backend and carries no device-cycle or unchanged-communication claim.

No actual source case was executed by a subagent. Root will invoke one batch
in a fresh batch-v1 namespace; no retry or third case is admitted by this note.
