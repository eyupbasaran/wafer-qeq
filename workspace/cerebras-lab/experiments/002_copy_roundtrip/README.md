# Experiment 002: Copy Round Trip

## Goal

Learn copy mode by sending host arrays into PE-local memory and copying the same arrays back.

## Cerebras Concepts

- `memcpy_h2d`
- `memcpy_d2h`
- `MemcpyDataType`
- `MemcpyOrder`
- Host/device dtype matching
- Writable exported device symbols

## Device Mapping

PE rectangle: `1x1`

Local memory per PE:

```text
f32_buffer[4]: f32
u32_buffer[4]: u32
```

Routes/colors: only SDK memcpy infrastructure.

Tasks/functions: none. This experiment only copies data.

Host transfer mode: copy mode.

## Build/Run

```bash
./commands.sh
```

## Validation

The host copies:

```text
f32_original = [0.5, 1.5, 2.5, 3.5]
u32_original = [0, 1, 2, 3]
```

Then it copies both arrays back and checks exact equality:

```python
np.testing.assert_array_equal(f32_back, f32_original)
np.testing.assert_array_equal(u32_back, u32_original)
```

## What To Notice

- `layout.csl` exports both buffers with the final flag set to `true`, because the host writes into them.
- `pe.csl` exports writable buffer pointers as `var`, not `const`, so their mutability matches the layout declarations.
- `pe.csl` has no compute function. The PE only owns memory in this experiment.
- `run.py` performs host-to-device copies before device-to-host copies.
- `MemcpyDataType.MEMCPY_32BIT` is used for both `f32` and `u32` because both are 32-bit values.
