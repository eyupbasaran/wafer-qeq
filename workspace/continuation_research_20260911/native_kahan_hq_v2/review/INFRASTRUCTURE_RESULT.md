# V2 saved infrastructure result

Status: **PASS_NATIVE_OPERATION_INFRASTRUCTURE_REPLAY_PENDING**. The dynamic
saved-only audit reports `overall_operation_pass=true` and actual operation
`PASS_NATIVE_KAHAN_HQ_PROTOCOL_SIX_CALLS`. This establishes the infrastructure
boundary; the parent's independent numerical audit remains a separate gate.

## Exact observed boundaries

| Boundary | Result |
| --- | --- |
| Package | Exact frozen 93,434-byte package and all 14 indexed deployed files match. |
| Retrieval | All 144 returned files equal their original archive bytes; all 143 indexed hashes match. Zero exclusions. Inventory-returned payload is 6,821,687 B; compressed return is 2,463,599 B. |
| Fresh resources | Available RAM 15,512,391,680 B and disk 6,199,820,288 B exceed frozen 2 GiB / 1 GiB floors. Full SDK image/helper hash receipts match. No peak-usage claim. |
| Compile | One invocation, process group 40404: exit 0, known terminated, 32.627994 s, no timeout, error, signal cleanup, or remaining live descendant recorded. |
| Runtime | One session, process group 40527: exit 0, known terminated, 397.425753 s below 480 s, no timeout, error, signal cleanup, or remaining live descendant recorded. |
| Bootstrap / SSH | Both exit 0, known terminated, no timeout/errors/additional cleanup. Launcher wall 435.313 s. No retry. |
| Completion records | Six paired host launches and six per-call protocol validations. All 204 reads and 57 writes have paired begin/end stages; one stop begin/end. Required result.json, capture.json, and raw/matrix-after.npz exist. Fourteen raw NPZ records survive; this reviewer did not load their arrays. |
| Static ELF | 64 compute / 78 original images unchanged from their pre-runtime records; exact parameter echo and low-address section/load checks pass. Maximum low-memory end 35,952 B, leaving 13,200 B below 49,152 B. |
| Auxiliary ELF | Exactly three generated auxiliaries, 81 ELF files total. Independent recheck is semantically identical to the remote postruntime-memory.json. Auxiliary loader/SRAM/placement semantics remain unqualified. |
| Traces | Final trace inventory and full preserved inventory contain no simfab trace files: zero bytes. No trace/simlog cutoff; sim.log is 7,930 B. |

The final host stage is stop completion at 18:37:05.853067 UTC. Simulator logs
show normal no-data-movement stopping, not a caught termination signal or a
fatal/error/assert diagnostic. This does not convert orchestration durations to
device-performance measurements.

Known termination means the saved reaped-leader and non-zombie process-group
census, not a new remote census or a statement about unrelated VM processes.
Static headroom does not prove dynamic stack/spill safety or complete placement
semantics. Generated files have zero allocated-section bytes but nonzero
PT_LOAD payloads. MEMCPY_XY_ROUTES retains a six-file-byte/two-memory-byte load
field discrepancy; its SDK interpretation is preserved as unknown, not accepted
as conventional loader behavior. No numerical, solver, checkpoint, full-water,
hardware, or accepted-solve latency claim is made here.

## Audit custody

`inspect_infrastructure.py` was executed once locally through the preserved
`local_once.py` with a 60 s limit. One child, exit 0, known terminated, no failure;
0.24846370000159368 s whole wall and 0.234375 s CPU. The auditor explicitly
computes clean process predicates and dynamic operation disposition, in addition
to archive/hash/ELF/resource/trace assertions. No network, SDK, compiler,
simulator, numerical-array loads, or new scientific arithmetic were executed.
V1 and returned evidence were not modified.

| Artifact | SHA-256 |
| --- | --- |
| Frozen package | 780e0815a01ae884e193801a1f8c869b36f9d4642125f205ae3ad894e5e9d8e7 |
| Original returned archive | 111ecd7d219c3d59492b15c5cc1598378734557715b80eb37afb516b12be9c1d |
| Retrieval manifest | be643e1a54a42593eb7ab5c5340145938217f101cc534fc673d4114e6487fb85 |
| Actual operation record | f16126c41b1f6cdc979ef184e769faee391b8f9fd08b50a299120f5f04db4ee2 |
| Infrastructure auditor source | 8c841bc7700a29246125a7d4775418f830ec2398367ab5475d72c33cd9a70e3e |
| Infrastructure result | 73f0335da4172b4fb5e1fb7916d019328624551d47cf3ad595b66b0744785484 |
| Independent ELF recheck/inventory | 20dce8782e0b77531b0f3f673822cd4ca9e81d1920ed114329ebd89e6c35679b |
| Outer local process receipt | 52e3c546a04d9e119d21acff24d80f4d8de12ce077dab2001a6f23436670252b |

Full deployed source/driver/input hashes are transitively bound by the frozen
package and directly rechecked against its manifest. Additional individual
source, process, trace, log, and evidence hashes are retained in the result JSON.
