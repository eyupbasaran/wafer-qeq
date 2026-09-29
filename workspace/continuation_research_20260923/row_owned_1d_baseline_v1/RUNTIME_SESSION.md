# Live one-product 1D accuracy test

At approximately 05:00 Istanbul on 23 September, root launched the single reviewed runtime. Exec session **83882** is the only live remote operation. Poll that session; never start the launcher again.

- Launcher: `runtime_control_v1/launch_once.py`, SHA `a9e8537c3674a1e4315496def58b37263e2995c04127227932beb3a6042e5d57`.
- Remote helper SHA: `bd14cfed4e645e1d9cf1356ec6715f2415404e17584187c1f73d49a04dffb8d4`.
- ACK helper SHA: `af8a1950d336e13c53f762e6ea4a7b7e6608fb23aaf20c560f4f85ed52a5c1c8`.
- Namespace: `/home/ubuntu/qeq-row-owned1d-checkpoint55-20260923-runtime-v1`.
- Compile predecessor: `9299a5ad7230ff95c1f87522754f053126683a254948fc255a9509eaf5c66d55`, acknowledged exactly.
- One simulator session, one external `start`, one saved q55 product, epoch1/mode0. No compile, retry, cleanup or shutdown.
- Runtime cap 5,400 seconds; outer 5,640; transport 5,880; total deadline 6,300. No extensions.

Root read the source contract, driver, raw-session checker, numerical auditor, compile admission, generated launcher and remote helper. Thirty final offline tests passed; an additional actual local final-review capture passed. Original compiled memory and all CSR initializers were replayed during preparation.

After complete retrieval, inspect the actual operation and receipt. Run local ACK review and one exact ACK using `runtime_control_v1/acknowledge_once.py`; verify shutdown remains cancelled. Only then run `runtime_tools/finalize.py` under the bounded local runner into a fresh capture. Numerical rejection remains a result. Do not infer numerical success from readback completion.

The driver captures all 3,000 outputs, all 1,000 PE status/collective/time records, CSR prefixes and eight fixed gathered-vector replicas. It does not prove complete runtime matrix persistence or all unsampled replicas. The timing interval includes additional full-vector finite checks, so the 2D timing comparison is not instrumentation-matched.

Keep VM on. No physical wafer execution. The concurrent full-row host controls have completed and are independently audited in `fullrow_solver_screen_v1/RESULT.md`; they are not evidence of native solver convergence.
