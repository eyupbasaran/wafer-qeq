# Experiment 005: Single-PE SAXPY

## Goal

Port a simple C loop to one PE and pass a scalar argument from host Python into a CSL function.

## C Kernel

```c
void saxpy(float *y, const float *x, float a, int n) {
    for (int i = 0; i < n; i++) {
        y[i] = a * x[i] + y[i];
    }
}
```

`SAXPY` means single-precision A times X plus Y:

```text
y = a * x + y
```

## Device Mapping

PE rectangle: `1x1`

| C object | CSL mapping |
| - | - |
| `x` | PE-local `var x: [N]f32` |
| `y` | PE-local `var y: [N]f32` |
| `a` | Host-callable function argument `saxpy(a: f32)` |
| `n` | Compile-time parameter `N` |
| loop | CSL `for (@range(i16, N))` |

Exports:

```text
x     host writes input x
y     host writes initial y and reads updated y
saxpy host launches compute function with scalar a
```

## Build/Run

```bash
./commands.sh
```

## Validation

The host creates deterministic random inputs:

```python
rng = np.random.default_rng(0)
x = rng.normal(size=N).astype(np.float32)
y = rng.normal(size=N).astype(np.float32)
a = np.float32(1.25)
expected = a * x + y
```

Then it copies `x` and `y` to the PE, launches:

```python
runner.launch("saxpy", a, nonblock=False)
```

Finally it copies `y` back and checks:

```python
np.testing.assert_allclose(result, expected, rtol=1e-5, atol=1e-5)
```

## What To Notice

- `x` and `y` are both mutable exports because the host writes both arrays.
- `a` is not stored as a PE-local variable; it is passed directly into the launched device function.
- `N` is still fixed at compile time with `--params=N:16`.
- This is the first experiment that looks like a normal C numerical kernel.
