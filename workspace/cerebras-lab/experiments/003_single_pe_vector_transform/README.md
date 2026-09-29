# Experiment 003: Single-PE Vector Transform

## Goal

Write the first real device function: copy `x` into PE-local memory, launch `compute()`, and copy `y` back.

The kernel is:

```c
for (int i = 0; i < N; i++) {
    y[i] = 2.0f * x[i] + 1.0f;
}
```

## Cerebras Concepts

- Compile-time parameter `N`
- Host-to-device copy
- Host-launched device function
- Device-to-host copy
- PE-local input/output arrays
- Floating-point validation

## Device Mapping

PE rectangle: `1x1`

Local memory per PE:

```text
x[N]: f32
y[N]: f32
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

`commands.sh` sets:

```bash
--params=N:16
```

## Validation

The host creates:

```python
x = np.arange(N, dtype=np.float32)
expected = 2.0 * x + 1.0
```

Then it checks:

```python
np.testing.assert_allclose(result, expected, rtol=1e-5, atol=1e-5)
```

## What To Notice

- `layout.csl` declares `param N: i16` and passes it to `pe.csl`.
- `run.py` reads `N` from `out/out.json`, so host and device use the same compile-time value.
- `x` is exported writable because the host copies into it.
- `y` is exported read-only because the host only copies it back.
- This is the first experiment with both data movement and PE-local compute.
