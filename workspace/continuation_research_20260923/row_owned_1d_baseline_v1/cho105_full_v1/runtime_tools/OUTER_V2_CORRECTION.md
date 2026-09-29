# Additive CHO runtime path correction

The v1 local review failed before SSH because the copied launcher and ACK helper resolved the workspace one directory too shallow. The copied collector also retained the source-arm parent index after relocation. Preserve v1 controls, preparation, fixture, source, and failed local review unchanged.

V2 changes only local paths, fresh runtime-v2 job/namespace names, local qualification records, and final audit output names. Compile receipts, compiled sources, fixture bytes, SDK driver, arithmetic, gates, 1200/1380/1440-second bounds, and all 27 readbacks are unchanged. Each ABI has additive `prepare_outer_v2.py` and `finalize_outer_v2.py`; neither generates controls until the actual compile/ACK admission passes.

The regression writes explicitly synthetic-only generated sources into retained sibling directories at the exact real-control depth. It imports launcher, ACK, collector and lifecycle while subprocess creation is denied, checks all active local paths, and compiles bootstrap/collector query without executing either. These synthetic directories have no preparation, package, launch intent, or real operation receipt.

Actual commands after root review use the existing per-arm fixture:

`python -B abi5/prepare_outer_v2.py --compile-receipt-sha256 ACTUAL --runtime-seconds 1200 --fixture-manifest-sha256 ACTUAL`

Then root reviews `../runtime_control_abi5_v2/launch_once.py --review` before any transport. ABI6 uses the corresponding additive paths only after its own actual compile and ACK.
