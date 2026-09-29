# Live resident ABI4 compile

Local exec session55025 is the sole live remote operation. Poll this existing session; do not duplicate it or add observational SSH.

Namespace: `/home/ubuntu/qeq-resident-compensated-probe-20260923-compile-v1`. Job: `qeq-resident-compensated-probe-compile-v1-20260923`. This operation compiles source manifest2435ff6bdd22f879898858202e29881c215f31f26566a7b99e63d1af47ef68c0 once, at most1200seconds/max2workers. It does not run the simulator. Gates: all1000ELFs,48128maximum static end/1024reserve, all initializer words, exact complete retrieval, no cleanup or retry. VM stays on.

Local20controller tests, preparation and review passed; an independent agent reviewed the controller and found no blocker. Root reviewed the parent controller and exact generated transformations. Predecessor matched ordinary runtime receiptf9aa254bb120277e84ec4fe07072ac2ba0614fac6af87ed573e6f2d7232f25ff is completely retrieved and ACKed with shutdown disabled. Its numerical screen rejected as an expected valid control outcome.

Compile control SHA268e0e61fcaf693817233cec2784da8b5ce922fade219c0c15b7a8c08a3f106c; remote SHA97a0087657ce3e4f1da74fb23423a5bfd29cad3a22180837fc330361142ebe60. Preserve all outcomes. On completion inspect small `compile_control_v1/attempt-v1/result.json`; never print the giant EVIDENCE line. Review/ACK exact actual receipt via control.py ack-review/ack. Confirm timer cancelled, requested=false,deadline=null.

Only a successful actual compile and exact ACK permit local runtime preparation. The source-only runtime adapter is `runtime_tools/prepare_runtime.py`; root has read it and the driver/numerical/protocol/collective helpers. A joined finalizer is being added. Runtime will remain one start/at most3H in one session; no full solve or performance claim. Do not invoke preparation with a guessed receipt.

Standalone compensated q55/q48/q55 repeat controls remain preserved and unlaunched; resident integration is now prioritized.
