# Independent native timing host/launch gate

No concrete prelaunch blocker was found in the final reviewed revision. This verdict is limited to source review and local fake/mocked tests; it is not compilation, simulator success, a timing result or a performance claim.

## Final identities

- Driver: `4ab90212937957d1b2f194009591614560ce07d400ed47065435de4acf5e90f6`.
- Remote runner: `7889dfbd4747fe1d75017a21e7268d972150897f3f6c2624fa8d53e16c3d8c09`.
- Launcher: `8cafb7a3980cea4973c846dc5b4e234602579e4af89a2f983e2aae6c0ce143b3`.
- Static ELF helper: `6c08f2b70c662eba4310a34a1d77e2a32b24e641b3c94105ed8199c664942833`.
- Exact original native fixture: `e8f27666666bda5187c3fd537174b5f166177cdd57b253d45b9e3729237a80f1`.
- Exact arrays: `b1382067a9099e887de0725f059f4fa509569fcca6a07c3862979a49373df093`.

The kernel/layout hashes and thirteen-file source closure are recorded separately in `../SOURCE_REVIEW.md`. No device source or numerical fixture was changed during this host review.

## Driver findings

The prescribed sequence is six calls to `start` only: wrapper-only, `s`, `t`, `s`, `t`, wrapper-only. No legacy `f_spmv`, `f_tic`, `f_toc` or host-separated timing call is invoked. The constructor requests trace suppression explicitly. Transfers use the qualified COL_MAJOR mapping with blocking completion, and each input/configuration is echoed before launch. Matrix and input echoes, exact dyadic error bounds, sentinel output, all state fields and the root-only local-clock endpoints are enforced. The compiler parameter dictionary must match the exact string-valued native parameters before any SDK session starts.

The complete successful call sequence produces **91 raw records, 81,344 returned 32-bit staging words and 119 recorded H2D/D2H/entrypoint operations**. This is a host-protocol inventory, not an instruction or performance count. Four numerical calls check 768 scalar outputs. A failed read stores its partially filled sentinel-initialized buffer as incomplete, retains previous completed captures, stops further epochs and attempts SDK stop once. A stop failure also makes the operation fail.

Every successful interval uses the designated root `(7,7)` and is described as simulator release-to-completion-gather cycles. Native input is preloaded in its column-owned layout. Redistribution is explicitly excluded, and no solver-ready ratio is licensed by this gate. Wrapper-only output and scope are distinguished from native full-reset cost; the driver does not subtract a baseline.

## Runner and transport findings

The operation authenticates the package, original fixture/arrays and installed SDK helper/image. It requires a fresh namespace and checks memory/disk headroom. It issues one compiler command bounded to 180 seconds, then an all-stored-ELF static gate, then at most one runtime command bounded to 480 seconds. Any compile/static/runtime failure stops the subsequent branch. The exact fabric is 15-by-10 with offset `(4,1)` and an 8-by-8 compute rectangle. No route dump or existing-directory cleanup is requested.

Runtime trace and simulator-log sizes have sampled termination thresholds of 16 MiB and 1 MiB, respectively. Trace inventory is retained on failure as well as success; a successful operation requires zero trace files. These controls are sampled watchdogs, not hard resource quotas or complete peak-memory guarantees.

The first copied harness had the same leader-exit and outer-timeout cleanup gaps identified earlier in the CPU harness. The main agent preserved it in `pre-safety-hardening-v1` and corrected the new runner before launch. Final command cleanup checks for living owned-group descendants after leader exit, signals only that PGID, escalates TERM to KILL, and fails closed on persistent census errors. An outer TERM raises into command cleanup. The bootstrap uses a separate runner process, 750 seconds, TERM with 30 seconds of grace, then a flagged last-resort KILL and 10-second wait. It preserves a runner-status receipt and proceeds toward evidence retrieval for an ordinary nonzero return. The one-SSH launcher uses a 950-second local bound and one connection attempt, with exclusive local capture and hash-verified retrieval.

Forced outer KILL or an exceptional interruption outside the active-command cleanup region cannot certify the fate of all separately sessioned descendants. Such outcomes require an explicit owned-process census before another remote operation. Transport failure can also prevent a complete returned manifest. Neither contingency should be described as proven cleanup merely because the direct process exited.

## Local tests and limits

The five existing fake-runtime driver tests were read in full. Their success-path test checks the complete 91-record/81,344-word/119-operation inventory and six `start` calls; their negative cases include state, clock, body, config/input/matrix mutation, numerical error, partial D2H, launch and stop failure.

This independent review added **12 passing tests**, zero failures/errors, in `independent-host-gate-v2`:

- All twelve wrapper fields and four body fields at root and two non-root PEs.
- Second-word timestamp carry, zero/decreasing/out-of-range timestamps, nonfinite/subnormal outputs.
- Wrong native ownership and extra returned symbols.
- Exact compiled parameters before session entry.
- One compile, static gate, one runtime, fixed bounds and failure-stop cases.
- Trace/log caps, timeout, outer TERM, leader-descendant race and persistent census failure.
- The actual constructed bootstrap AST, failed transport without retry, and actual outer-guard normal/TERM/KILL control paths with fake processes.

No test here launched SSH, a compiler, the SDK, a simulator or a scientific computation. Temporary local test fixtures were exclusive to the new review namespace. Actual source custody, all returned raw bits, numerical bounds, positive timing intervals and compiled static memory still require the post-run independent audit.
