# Continuation, 23 September, approximately 04:45 Istanbul

Goal remains active. Keep the existing VM on. Simulator only; no physical device access, resizing, cleanup, overwrites or automatic retries. Root alone dispatches one remote operation at a time. The unanswered Sep23/Sep24 10AM deadline ambiguity must not trigger shutdown.

## Sole live remote operation

Exec session **26627** is the independent 1D baseline compile. Do not relaunch. Controller: `row_owned_1d_baseline_v1/compile_control_v2/control.py`, SHA `52c821a603c291596c605d37581a746e26872c606ec22f9a428becf9217bcbe4`. It passed 20 offline tests, independent review, actual local preparation and review. Namespace `/home/ubuntu/qeq-row-owned1d-spmv-20260923-compile-v2`; one compiler, two workers, 1,200-second compiler cap. No runtime or shutdown.

Actual predecessor is the acknowledged resident compile failure `d161e7d86aa1c6834ae94a6b59db30ac700b0d40f09c06de679f4961d5538d1a`. The v1 draft requiring a resident runtime is preserved and unused. Candidate manifest `3f75ffd76a38a3afec74a645707a559e56523c1ccf3d204736199daa55a6ac98` is unchanged.

After complete retrieval, perform exact local ack-review and one ACK with the actual receipt. Confirm requested=false/deadline=null. Runtime is admissible only after actual PASS for all 1,000 ELFs, exact CSR initializers and allocated memory end <=48,128 bytes. Do not salvage a failed build.

## Completed findings

1. Matched ordinary/compensated native saved-q55 pair: 242,147 versus 345,282 instrumented cycles (+42.59%). Projected product error 7.0970e-7 versus 2.6519e-7 (2.676x smaller). Host residual proxy 7.6348e-7 versus 4.1074e-7; only compensated passes the unchanged 5e-7 screen. One session per arm, same source except arithmetic, no full solver or runtime distribution. See matched `RESULT.md` and receipt-bound `paired-comparison-v1.json`.
2. Four audited owner-first host solver controls: ordinary reaches the 200-update cap with true endpoint residuals 1.3315e-6/1.4153e-6. Both compensated side-priority orders accept at 56 updates, 62 products and 494 SUMs, true residual 3.6001e-7. This is a fixed host association model, not native convergence or a speedup ratio against a converged baseline.
3. Posthoc objective diagnostic: all ordinary endpoints already meet the 1e-6 maximum-charge gate. After separately documented neutral projection, ordinary objective gaps are approximately 4.1e-10/4.3e-10 and compensated 4.8e-11 in model units. Physical observable significance is unknown. Do not claim chemistry is broken by the ordinary residual failure.
4. Full-row host Neumaier products for q48/q54/q55 pass the product-accuracy screen. Their residual proxies are 9.6100e-7/5.6832e-7/3.5986e-7; only q55 meets 5e-7. No native fit, gather, solver or speed claim yet.
5. Resident ABI4 compile failed PE linker memory after 914.712 seconds, no timeout. Complete receipt and exact ACK retained; no runtime executed. See resident `RESULT.md`.

## Parallel local tasks

- `checkpoint_control_diagnosis`: read-only diagnosis of actual resident linker-memory failure. No new source/controller or remote action.
- `checkpoint_runtime_diagnosis`: 1D accuracy-only q55 driver/auditor. Proposed one session/start; full outputs/status/root time words; eight frozen full-vector replica samples and CSR prefixes. 26 D2H calls/636,000 wire bytes; three H2D/32,000 bytes. Does not certify unsampled gather or complete runtime-matrix persistence. Unmatched timed finite-vector validation must be disclosed. Actual runtime preparation waits for successful compile plus ACK.
- `checkpoint_screen_review`: two prospective host full-row checkpoint solver controls, naive versus Neumaier, otherwise matched to the owner-first experiment. Parent must review before actual cases. No network.

## Research judgment

There is a demonstrated accuracy/cost tradeoff and a host convergence difference. There is still no native accepted full solve, accepted-time-to-solution improvement or publishable contribution established. Compensation, row-wise precision, 1D/2D mapping, reliable updates and communication-reduced QEq are established prior art. Prefer a strong simple baseline to defending the more complicated implementation.
