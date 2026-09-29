# Updated scratch feasibility after the selective-parent compile

The actual selective/exact full-solver parent now has a maximum compute-image low-memory end of **45,360 bytes**. Under the fixed48,128-byte ceiling, which preserves a1,024-byte reserve within48KiB SRAM, that leaves **2,768 bytes**.

The proposed pairwise scratch adds exactly2,048 payload bytes, leaving only **720 bytes before changes in code, alignment, descriptors or spills**. The pairwise body replaces the Neumaier body, so the compiled code delta could have either sign. Source length cannot determine that delta. The earlier5,120-byte margin belongs to the older full solver with its original gather and is no longer the appropriate parent estimate.

The pairwise preview remains unfrozen and uncompiled. Static fit is unknown. This note does not modify the preserved preview, manifest or parent source.

Invalid-path tests also have a precise scope: the host toy model raises on a nonfinite/subnormal intermediate, while the native checked helper records an error and returns a placeholder before continuing to the consensus failure path. Tests establish valid-domain arithmetic equivalence and fail-closed intent, not identical invalid-output words.
