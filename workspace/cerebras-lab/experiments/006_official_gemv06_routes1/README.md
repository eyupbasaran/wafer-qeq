# Experiment 006: Official GEMV 06 Routes

## Goal

Run the official SDK `gemv-06-routes-1` tutorial so CSViz has a small multi-PE communication pattern to inspect.

## Why This Is Useful

This example splits GEMV across two neighboring PEs. The left PE computes a partial result, sends it east on color `0`, and the right PE receives it from the west and adds it into its local result.

That makes it a better CSViz learning target than a single-PE example:

- there are two active program PEs;
- color `0` is an explicit algorithm route;
- memcpy colors still appear, so you can distinguish runtime traffic from program traffic;
- instruction and wavelet traces can be compared between sender and receiver PEs.

## Build/Run

```bash
./commands.sh
```

The wrapper cleans generated simulator artifacts and runs the WSE-3 command script.

## Expected CSViz Focus

- Left PE: `P4.1`
- Right PE: `P5.1`
- Algorithm color: `0`
- Runtime/memcpy colors: commonly `21`, `22`, `23`
