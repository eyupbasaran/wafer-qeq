# Experiment 000: Official GEMV 01

## Goal

Rebuild the official `gemv-01-complete-program` example unchanged, then explain the host/device anatomy of a minimal Cerebras SDK program.

## Cerebras Concepts

- One PE rectangle
- CSL layout file
- PE-local CSL program
- Exported device symbol
- Host-callable device function
- `SdkRuntime`
- `memcpy_d2h`
- CPU reference comparison

## Source

Copied from SDK 2.10.0:

```text
csl-extras-202604101435-6-d2f7d96e/examples/tutorials/gemv-01-complete-program
```

The official source files are kept intact:

- `layout.csl`
- `pe_program.csl`
- `run.py`
- `commands_wse2.sh`
- `commands_wse3.sh`
- `README.rst`

This lab adds only `commands.sh` and this README.

## Build/Run

```bash
./commands.sh
```

The wrapper cleans generated simulator artifacts and runs the WSE-3 command script.

## Current Anatomy

Layout file: `layout.csl`

PE code: `pe_program.csl`

Host driver: `run.py`

Expected result is computed in `run.py`:

```python
y_expected = A@x + b
```

Copied-back symbol: `y`

Host-callable function: `init_and_compute`

Compile flags used by `commands_wse3.sh`:

```bash
cslc --arch=wse3 ./layout.csl --fabric-dims=8,3 \
  --fabric-offsets=4,1 -o out --memcpy --channels 1
```

## Validation

The host reads `y` from device memory and checks:

```python
np.testing.assert_allclose(y_result, y_expected, atol=0.01, rtol=0)
```

Expected terminal result:

```text
SUCCESS!
```

## Questions To Answer

- What does `@set_rectangle(1, 1)` do?
- Why does `layout.csl` import `<memcpy/get_params>`?
- Why does `pe_program.csl` import `<memcpy/memcpy>`?
- What does `sys_mod.unblock_cmd_stream()` unblock?
- Why does the host call `runner.load()` and `runner.run()` before `runner.launch()`?
- What does `runner.get_id("y")` return?
- What happens if `--memcpy` is removed?
- What happens if `--channels 1` is changed to `--channels 2`?

## Completion Condition

This experiment is complete when:

- CI runs this repo copy and passes.
- You can describe each file's role.
- You can explain how the CPU reference and device result are compared.
