# Three-call compensated reset screen

The fixed sequence is q55, q48, q55 at mode0 epochs1,2,3 in one fresh SDK session. No matrix is uploaded. The source/driver/numerical gates are unchanged from their preserved reviewed versions. This tests repeated-call state and per-input accuracy; it does not run a solver.

Preparation requires the explicit actual successful repeat compile receipt and its exact acknowledged record. The complete compiled inventory, all1000 source/ELF images,1024-byte static reserve and every initialized matrix word are checked locally and again before runtime. The source manifest is8f8033d971a26f51bfbb23bf6ed1dcc7bde3defd17363f017df6882e1d578d7a. No provisional or default receipt is used.

Runtime namespace: `/home/ubuntu/qeq-compensated-repeat-checkpoint-20260923-runtime-v1`. Job: `qeq-compensated-repeat-checkpoint-runtime-v1-20260923`. The preceding exact job is the repeat compile. All former namespaces and results remain unchanged.

## Approved prospective bounds

One SDK process is capped at5400 seconds, with runner5580, outer5640, SSH transport5880 and fixed overall deadline6300 seconds. There is no retry or within-run extension. This is a new operation, not an extension of an earlier one.

The cap is grounded in the completed compensated q55 host-stage log: initial/final matrix-prefix stages took roughly146/157 seconds, input echoes81 seconds, and start through full snapshot1115 seconds. The three additional per-call poison echoes have observed single-symbol costs totalling about152 seconds. Repeating these costs yields an approximate4350-second budget, with24% margin to5400 seconds. These host intervals contain device waits; they are not pure transfer costs or hardware-performance measurements. Source: `compensated_checkpoint_screen_v1/runtime_control_v1/runtime-v1/retrieved/logs/runtime.stderr` and its receipt-bound runtime status.

## Handoff after the real compile and exact ACK

1. `python -B runtime_tools/prepare_runtime.py --compile-receipt-sha256 ACTUAL_SHA256`
2. Local review: `python -B runtime_control_v1/launch_once.py --review`
3. Root-only dispatch: `python -B runtime_control_v1/launch_once.py --launch-approved`
4. After full retrieval, local ACK review and then the sole exact acknowledgement: `acknowledge_once.py --receipt-sha256 ACTUAL_RUNTIME_SHA --review`, followed by `--acknowledge-approved`.
5. `python -B runtime_tools/finalize.py`

Retrieval and exact ACK preserve failed runtime outcomes too. ACK cancels the installed shutdown countdown and leaves the VM on. Final scientific auditing runs only after complete successful native protocol readback and acknowledged custody; each epoch is replayed separately against the unchanged unique-input numerical auditor. q48 can correctly remain outside endpoint gates and must retain that classification. Equal repeated q55 bits are reported separately, never substituted for accuracy checks. No numerical reference output is present in the remote package.
