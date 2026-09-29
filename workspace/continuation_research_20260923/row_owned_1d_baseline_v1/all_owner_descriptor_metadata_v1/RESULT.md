# All-owner descriptor metadata result

The single planned host-only construction completed all2,000 owners in10.51s under the120s watchdog. The independent saved-program audit passed in8.68s. It expanded all106,000 group maps without importing the encoder or generating new programs, checked maximality and offsets, and reproduced the byte distributions and metadata-only proxy calculations. No numerical products, solver, compiler, SDK or remote operations were run.

| Mapping | Descriptors min / median / max | Worst owner | Complete metadata min / median / max, bytes | Owners above834 descriptors |
|---|---:|---:|---:|---:|
| Geometric RCB |25 /148 /203|565|1,382 /2,120 /2,450|0|
| Current random |45 /758 /1,141|887|1,502 /5,780 /8,078|238|

Complete metadata is6D+1232 bytes, including all masks, u32 rank/count arrays and54u16 group offsets. Four-byte-aligned uniform metadata is2,452B for geometry and8,080B for random. The earlier14-case shared834 capacity used5,112B of descriptor+offset storage alone; the corresponding complete metadata was6,236B. That shared capacity substantially overprovisions geometry and misses238 random owners. Even the geometry diagnostic selection did not contain its worst descriptor owner: selected geometric owners need138–178 descriptors; all-owner maximum is203.

The earlier bitset proxy contains968B of metadata. Replacing that term with complete retained-mask/u32 descriptor metadata, with alignment, gives the following conditional estimates:

| Mapping / active RHS | Earlier maximum proxy | Per-owner-sized maximum; failures /1,000 | Per-mapping uniform maximum; failures /1,000 |
|---|---:|---:|---:|
| Geometric /1|44,122|45,454;0|45,606;0|
| Geometric /2|48,798|50,130;699|50,282;953|
| Random /1|46,920|53,800;920|54,032;1,000|
| Random /2|54,424|61,076;1,000|61,536;1,000|

Failure here means exceeding the48,128-byte static reserve threshold in the retained proxy, not an observed linker failure. A common1,141-descriptor capacity for both mappings would also push all1,000 geometric RHS1 proxies above the threshold (maximum51,234B). Mapping-specific capacities therefore matter materially to this accounting; owner-specific capacities save further memory but have not been compiled.

The strongest supported conclusion is structural: geometric ordering yields much smaller complete descriptor programs, and its one-RHS conditional storage estimate remains below the existing threshold with one uniform geometric capacity. Its two-RHS estimate does not fit everywhere. This is not linked-fit evidence. The proxy retains26,172B of other allocation from a prior solver with23,900B maximum text, then adds4,096B for unknown new code. New descriptor validation, DSDs, tasks, alignment and solver state could exceed that allowance. The hypothetical RHS1 buffer estimate also differs from the actual MAX_RHS2-stride2 microkernel. No speed conclusion follows from descriptor counts.

Evidence: plan `768338d94577064d868f033a4c8cb29b6f48305ad7967e1945bdbae5f5586ceb`; result `121c3dc26d79eea347696247347055a1f8028cc9d9c92d751b522f3be70d2ebf`; independent audit `4ae21b74021cdbc97c1433777cb070e30295288070cec30f64ad97e8c94e3666`. Complete saved programs are `result-v1/geometric_rcb-programs.npz` and `result-v1/current_random-programs.npz`. Original mapping and coefficient-equivalence evidence is preserved and referenced, not regenerated.
