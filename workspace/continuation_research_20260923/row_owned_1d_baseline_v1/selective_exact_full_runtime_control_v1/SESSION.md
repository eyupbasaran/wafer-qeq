# Native selective/exact cold-solve attempt

Launched one bounded SDK Fabric Simulator operation at approximately **04:20 UTC / 07:20 Istanbul on 23 September 2026**. Terminal session: **53952**. Resume this session; do not relaunch it or open another experimental SSH connection while unresolved.

The completed compile receipt is `cb0fff9fce80b401f74d92648bb45ad4ed36f2422b9fbad91708b48efbbd40f1`, with 2,039 files fully retrieved and acknowledged. All 1,000 CSR initializer checks passed. Compute static ends range from 44,656 to 45,360 bytes, leaving 2,768 bytes below the 48,128-byte reserve ceiling. Compiler wall time was 646.936 seconds; total compile operation/retrieval was 701.203 seconds. This establishes stored-image fit only.

The source candidate is `72ead088882f2602e2f4789c180e7e223da579d4639140004ad10a080d616a34`: full P2 recurrence, forward-naive Hp, Neumaier Hq and exact gather. The native online gate remains 5e-7, with independent final residual/charge gates of 1e-6 and scaled neutrality 2^-24. Maximum 200 updates and 400 H products. The separate host pairwise/Neumaier online-1e-6 controls do not change this operation.

The actual input-only fixture manifest is `4ffb3933bb750278f3c876c9ffd04738103c0260a32b09508d2ecbd412939cd0`. One 24,000-byte chi/B upload and one external start are allowed. Charges start at zero. No saved q55, host trajectory, expected solution, endpoint reference or matrix is uploaded. The driver retains 27 raw readbacks and complete terminal status/counters, with five simulator threads. There are no per-iteration host reads or eight full-vector replica reads.

Runtime limit: 5,400 seconds. Runner: 5,580; outer: 5,640; transport: 5,880; package deadline: 6,300. These are finite diagnostic bounds, not an expected completion time. A timeout does not establish deadlock or numerical nonconvergence. Host-stage events are diagnostic and not scientific cycle measurements.

Namespace: `/home/ubuntu/qeq-row-owned1d-selective-exact-full-20260923-runtime-v1`.

Job: `qeq-row-owned1d-selective-exact-full-runtime-v1-20260923`.

Local source, mock-runtime, outer and terminal tests passed (40 tests). Root and independent reviewer checked the source/custody adapter. Outer preparation replayed all ELF and CSR checks, and final local payload review passed. The VM stays on; no compiler, retry, cleanup or shutdown is part of this runtime operation.

After complete retrieval, inspect operation and runtime status plus raw driver outcome. Review and acknowledge the actual receipt with `acknowledge_once.py --receipt-sha256 ACTUAL --review`, then `--acknowledge-approved`, verifying the shutdown countdown remains cancelled. Only then run `selective_exact_full_runtime_v1/finalize_outer.py` in a fresh bounded local capture. Its independent endpoint audit determines acceptance. Do not call a retrieved cap, source error, timeout or endpoint failure a successful solve.

At launch there is still no accepted native full cold solve or demonstrated end-to-end solver speedup. The earlier matched operator gain is 24.09% fewer cycles (661,728 to 502,320), with all 3,000 output words identical. It remains a single-checkpoint simulator result.
