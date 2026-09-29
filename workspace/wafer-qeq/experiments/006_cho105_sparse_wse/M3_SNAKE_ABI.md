# M3 Hamiltonian-snake allgather-store ABI

This exchange-only arm is an equal-payload control for the exact 2-D
allgather.  It uses the same 15x7 ownership map and materializes the same
210-slot frozen-M1 vector on every PE, but serializes propagation along a
105-PE Hamiltonian row snake.

## Compile-time and resource contract

`layout_m3_snake.csl` requires `width=15`, `height=7`, `N=105`, and
`REDUCE_COLOR_ID=8`.  Colors 0--7 and queues 3--6 carry nearest-neighbor
payload; color 8 and queue 2 are used only by the pre-timing synchronization
allreduce.  Memcpy owns queues 0/1 and task IDs 21--23, the vendored allreduce
owns IDs 17--20, and the snake tasks use IDs 14--16.

Path position is row-snake order: even rows run west-to-east and odd rows run
east-to-west.  Row-major rank remains `py*15+px`, so final vector placement is

```text
global_vector[j]       = local_pair_of_row_major_owner_j[0]
global_vector[105 + j] = local_pair_of_row_major_owner_j[1]
```

No payload value enters floating-point arithmetic: all transfers are
two-word `mov32` operations.  Each of the 104 path edges carries all 105 owner
pairs exactly once across its two directions.  The exact source-counted
payload is therefore `104*105*2 = 21,840` f32 word-hops, equal to the 2-D arm,
while the dependency depth is 104 stages rather than 20.

## Host ABI

The exported buffers are `local_pair` (2 x f32), `global_vector`
(210 x f32), `status` (8 x u32), `time_words` (6 x u16), and `time_ref`
(3 x u16).  The required blocking launch sequence is:

1. H2D `local_pair`.
2. `enable_timer()`.
3. `sync()`.
4. `reference_timestamps()`.
5. `snake_allgather()`.
6. D2H and bitwise-validate status and all `105*210 = 22,050` f32 slots.

Only step 5 is locally timestamped.  Every PE unblocks its command stream
after its 104-stage state machine completes; there is no payload or completion
allreduce inside the measured region.

| Status slot | Required value | Meaning |
|---:|---:|---|
| 0 | 1 | successful completion |
| 1 | `py*15+px` | row-major owner rank |
| 2 | snake path position | owners received from the predecessor side |
| 3 | `104-path position` | owners received from the successor side |
| 4 | 4 | final `PHASE_DONE` marker |
| 5 | 2 | f32 words per owner |
| 6 | 210 | materialized slots per PE |
| 7 | 0 | no completion allreduce |

This arm controls logical payload volume, not instruction count: it includes
104 stage transitions and runtime path-position-to-owner reconstruction.
