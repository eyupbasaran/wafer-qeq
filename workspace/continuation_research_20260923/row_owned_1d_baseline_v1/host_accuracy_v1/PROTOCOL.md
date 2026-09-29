# Full-row baseline arithmetic screen

Execute exactly three source-informed host products, savedq48/q54/q55, using the frozen represented H32 and seed0 permutation. This checks the numerical feasibility of the complete-row1D source candidate, not its communication, compiler, timing, capacity or full solver.

Each permuted CSR row is accumulated in increasing column order with separately rounded FP32 products and standard Neumaier updates. Final output is rounded sum plus correction. There is no distributed partial-sum merge. Use the already tested FP32 primitive/model with width1 and band3000, selecting its sole local partial directly. Finite-normal-or-zero checks and the existing numerical screens are unchanged. No fallback, arithmetic adjustment or repeat is allowed within this fixed screen.

First run tiny synthetic tests; then one exclusive result operation with120-second outer and105-second cooperative caps. Authenticate the generated1D source manifest and every source file, matrix/input fixtures and unchanged numerical auditor. Preserve all three outputs/metrics, including any rejection. The repeated-vector SUM communication is not simulated by this arithmetic screen. No compiler, SDK, SSH or remote operation.
