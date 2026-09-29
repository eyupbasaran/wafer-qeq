# Experiment 001: Single-PE Constant Writer

## Goal

Write the smallest useful CSL program ourselves.

The device owns one `u32` result value. The host launches `set_value()`, the PE writes `42`, and the host copies the result back.

## Cerebras Concepts

- One PE
- PE-local memory
- Exported device symbol
- Host-callable device function
- Device-to-host copy
- Exact integer validation

## Device Mapping

PE rectangle: `1x1`

Local memory per PE:

```text
result[1]: u32
```

Routes/colors: only SDK memcpy infrastructure.

Tasks/functions:

```text
set_value()
```

Host transfer mode: copy mode, device to host.

## Build/Run

```bash
./commands.sh
```

## Validation

Expected output:

```text
[42]
```

The host validates with:

```python
np.testing.assert_array_equal(result, expected)
```

## What To Notice

- `layout.csl` exposes `result` and `set_value` to the host.
- `pe.csl` defines the actual PE-local `result` array and `set_value` function.
- `run.py` launches the device function before copying `result` back.
- `sys_mod.unblock_cmd_stream()` is still required after the host-launched function.
