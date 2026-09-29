# Implementation handoff

The producer is ready for independent guard review and parent-owned source execution. No actual source evaluation was performed during implementation.

`model.py` implements canonical complete-row FP32 trees and a deterministic40-block/75-column two-level model. Each term has one separately rounded multiply, each local tree uses its minimum power-of-two width, and every40-partial row is padded to64. Empty blocks return positive zero. The final online P2/norm/neutrality policy uses the exact frozen FP32 association and fixed q_after. It does not project q again.

`evaluate.py` authenticates the source manifests, saved checkpoint arrays, case result and independent prior audit before arithmetic and after all fourteen evaluations. Every full-row saved bit must reproduce. Seven no-clobber checkpoint NPZ files retain q_after, all3000×40 partials, both Hq/gradient/residual vectors and FP32 decision scalars. Control mismatch is an implementation/custody failure. A finite blocked last-state rejection is a completed adverse association result. The independent fourteen-product audit remains separate, as defined in EXECUTION_CONTRACT.md.

The callable API is `evaluate(output, prior_wall, prior_cpu)`. CLI uses `--output`, `--prior-wall`, `--prior-cpu`. Inputs are fixed by source hashes, not supplied to select a favorable state. `Guard` has injected clock/memory functions for synthetic negative tests. It checks30 aggregate seconds, existing resident remaining budget,04:30 UTC cutoff, sampled2GiB RSS and2GiB output bounds. The parent must use the independently reviewed outer bounded process launcher and its complete child-process accounting. The inner final receipt cannot include its own last write and process exit.

Five synthetic arithmetic groups pass in tests-v2. Tests-v1 preserves one failed test whose proposed contrast vector happened to yield2 in both trees. The corrected synthetic vector changes the expected comparison; no model or numerical policy changed. Both attempts are counted: processCPU0.6875s, inner active wall0.6196921999944607s. Their outer command wall durations were0.5287721s and0.5484464s. Independent reviewer test costs must also be added before the parent launches source work.

Source hashes at handoff:

- model.py:6091dd01957e8028f98616209eccd5425e0e74ab059e96e1fcc3d23462599452
- evaluate.py:323b5c6ef209f21552dac448b14d48013677b3568d126d863927a428eff17327
- test_model.py:e453d4ef6d2075d5ccb3b212c5283501f7988df1c7b5874d1ecbed13b8e37eb2
- EXECUTION_CONTRACT.md:b8118dbb0031a4e777b5565a55c6320ba522bdf0f85b44588ddd4815e8f9a6cb

The local-tree per-PE storage table is indexed[y][x]. It reports simultaneous padded local-row array components; a row-at-a-time design may require less scratch but has different input retention/access costs. The current native kernel streams three input values at a time, whereas the proposed local tree needs ordered terms. No full memory-fit, unchanged-network, native-association equivalence, solver convergence or performance claim follows from these host probes.
