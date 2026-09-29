# Preserved local review failure

The first generated runtime control passed package preparation but its explicit `launch_once.py --review` failed at module import. No runtime launch or SSH connection occurred.

`WORKSPACE=HERE.parents[2]` resolves one level too shallow inside `cho105_full_v1/runtime_control_abi5_v1`. The resulting transport path incorrectly contains `continuation_research_20260923/continuation_research_20260912`. The ACK has the analogous transport-path issue, and the relocated collector needs its own location-aware check.

Evidence is preserved in `review-bound-v1`, including empty stdout, traceback, child exit 1 and known-terminated status. The original generated controls, preparation and compiled sources must remain unchanged. An additive v2 runtime-control derivative will correct only local path bindings and use a fresh remote namespace. It must pass import and actual payload review at the intended nested location before any launch.

The separate ABI5 compiler completed successfully in 22.992 seconds. Its 114 returned files and all35 compute/CSR images were verified, and receipt `70b1887274307a7ebb95bc350cb4e21703baec195b27e730226ec6854f18c69f` was acknowledged with shutdown cancelled. This local adapter failure does not invalidate the compiled solver.
