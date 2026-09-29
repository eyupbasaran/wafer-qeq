# Experiment 004: Local Memory Budget

## Goal

Learn that PE memory is limited and local by allocating three PE-local arrays:

```text
x[N]: f32
y[N]: f32
tmp[N]: f32
```

The data footprint alone is:

```text
3 * N * 4 bytes
```

This does not include instruction memory or SDK runtime structures.

## Cerebras Concepts

- PE-local memory
- Compile-time array sizing
- Memory pressure
- Compile/run sweep
- Recording failure signatures

## Device Mapping

PE rectangle: `1x1`

Local memory per PE:

```text
x[N]: f32
y[N]: f32
tmp[N]: f32
```

Routes/colors: only SDK memcpy infrastructure.

Tasks/functions:

```text
compute()
```

Host transfer mode: copy mode.

## Build/Run

```bash
./commands.sh
```

By default, the sweep tries:

```text
N = 256, 1024, 2048, 4096, 8192
```

To override:

```bash
N_VALUES="256 1024" ./commands.sh
```

## Validation

For each case that compiles, the host copies `x` to the PE, launches:

```c
for (int i = 0; i < N; i++) {
    tmp[i] = 2.0f * x[i];
}
for (int i = 0; i < N; i++) {
    y[i] = tmp[i] + 1.0f;
}
```

Then the host copies `y` back and checks:

```python
np.testing.assert_allclose(result, expected, rtol=1e-5, atol=1e-5)
```

## Results

The run writes:

```text
results/memory_budget.csv
results/N<N>.log
```

The CSV columns are:

```text
N,array_bytes,compiles,runs,notes
```

Observed on the AWS simulator runner with SDK 2.10.0:

| N | Array bytes | Compiles? | Runs? | Notes |
| -: | -: | - | - | - |
| 256 | 3,072 | yes | yes | ok |
| 1024 | 12,288 | yes | yes | ok |
| 2048 | 24,576 | yes | yes | ok |
| 4096 | 49,152 | no | no | compile failed |
| 8192 | 98,304 | no | no | compile failed |

## What To Notice

- `N=4096` means three `f32` arrays consume 49,152 bytes before overhead.
- A PE has limited local memory, so usable `N` is smaller than the raw array-only calculation might suggest.
- Large global CPU-style arrays must be partitioned across many PEs.
