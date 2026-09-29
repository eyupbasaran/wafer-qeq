# SDK baseline orchestration review

No concrete prelaunch blocker remains in the reviewed source revision. Nineteen local fake-process tests pass. The actual compiler result, stored-image static-memory gate, SDK session completion, exact matrix/vector echoes and all 12,000 numerical outputs remain execution gates.

## Reviewed source identities

- `remote_runner.py`: `433c3adf638b2c68df271c51c50ce577c08aa96e444ab75ae3753ce56f0b9d80`.
- `launch_tiny.py`: `d29d3e3a715c9a6ec1f427d2479c8542d96f9dc664171596406553d33db79b72`.
- `elf_gate.py`: `6c08f2b70c662eba4310a34a1d77e2a32b24e641b3c94105ed8199c664942833`.
- `test_orchestration.py`: `94a6aca866bc1622a9fd336a274978e3195ded2d30ea2c3d230f3ac8249adca2`.

All eleven copied source files match the frozen host inventory and preserved Stage-C source bytes. The manifest and binary fixture match `4df33cf91273f4834964098411fffcdfcd415b27d2e0f059542274308c0d70f7` and `165f7744a9caa7070a1bd985b3c4cb632e06d5de36c2d1b44646ddae8bc4a0f0`. The standalone ELF helper matches its independently reviewed copy exactly. These checks establish the source/fixture identity; the numerical driver has its separate review.

## Tested control flow

The compile invocation uses the frozen native SDK source directory, exact ten-parameter dictionary, 47-by-27 fabric, offset (4,1), one channel and zero west/east buffers. `--out-routes` is absent. The fake success path invokes compile once, then the static gate, then one runtime command. Compilation failure skips memory inspection and runtime; static-gate failure skips runtime; runtime failure is not retried. Nonempty trace files, wrong numerical status, wrong scalar-call count or wrong output count reject the final PASS. Low available-memory and deadline failures prevent compilation.

The bootstrap captures one local SSH process call with `ConnectionAttempts=1`; this test intercepts it before process creation. Its generated Python performs one packaged-runner call, exclusive extraction, and the same reviewed bounded streaming retrieval. The source-level watchdog is AST-identical and retrieval suffix byte-identical to the accepted no-trace version. Reused tests exercise deadline refusal, normal completion, sampled trace threshold, TERM/KILL escalation, process-exit race and monitoring-exception cleanup against this new runner.

Evidence: `orchestration-tests-20260909T222236063746Z/{result.json,tests.txt}`. New fake local fixtures are retained in `orchestration-local-runs`. No SSH, compiler, SDK or scientific computation was executed by this review.

## Scope limits

The 16 MiB trace check is a sampled termination threshold. The 256 MiB retrieval limit applies to selected payload before generated inventory metadata. Temporary files are excluded from the inventory, and no cleanup occurs. The memory helper checks stored low-address sections and parameter echo; it does not prove dynamic-stack safety or formally authenticate physical destination encoding.

`compile_invocations` is assigned immediately before `command()`. On a deadline refusal inside that function it therefore counts a requested attempt, despite its label. Failed-run reports must inspect `logs/compile.status.json` before asserting an actual process invocation. Successful-path reports must likewise use the runtime/compiler receipts, not the bootstrap exit code alone.
