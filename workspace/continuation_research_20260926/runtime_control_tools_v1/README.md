# Matched 3,000-row runtime control

Local preparation and explicit root-owned launch for one dense or sparse arm.
This tool does not launch either arm automatically. The adapter author uses
only `prepare` and offline tests; the coordinating root owns all SSH calls.

## Frozen scope

- One SDK constructor/load/run, two input-only H2D calls, one `start`, two complete H applications, and one stop.
- Same 5,400-second SDK bound for both arms; supervisor 5,580 seconds, outer 5,640 seconds, publication margin 180 seconds.
- Current boot `f8e6ec29-0289-483e-b26e-de0fb325fd54`, instance `i-05427334d0e0bf830`, host `13.49.240.46`, deadline 26 September 2026 19:00 UTC.
- No compiler, solver, physical hardware, cleanup, automatic retry, or automatic acknowledgement.
- Exact admitted compile receipt, successful manual ACK, independent all-1,000-image ELF initializer proof, complete build inventory and source manifest are packaged and rejoined.
- Frozen harness v2 reads fixed static prefixes and complete dynamic state. It explicitly does not prove full runtime CSR/metadata persistence. All 6,000 numerical outputs still require the independent local oracle and native terminal-custody audit.
- Fatal-aware process supervision preserves diagnostic logs and terminates only owned groups. An unresolved process or bootstrap failure prevents a normal receipt and leaves the guard active.

## Root workflow

Use the workspace Python with `-B`. All paths below are relative to the workspace.

1. `adapter.py prepare --output NEW --arm dense|sparse --compile-control ACTUAL_COMPILE --admission ACTUAL_ADMISSION --harness continuation_research_20260926/operator_harness_v2 --fixture continuation_research_20260926/operator_harness_v1/fixture-v1 --runtime-seconds 5400 --version v1`
2. Review the fresh preparation and frozen package. `adapter.py launch --output NEW` requests exactly one SSH dispatch. A transport failure never triggers another launch.
3. `adapter.py progress --output NEW` is an explicit read-only observation, including owned PID/start-tick handles and runtime status. It does not advance guard state.
4. After a terminal receipt exists, `adapter.py collect --output NEW` retrieves once into fresh `retrieval-v1`, verifies all receipt bytes and original package files, and preserves raw captures. A failed runtime can be retrieved without being called successful.
5. Perform the independent host numerical/status/clock audit. `adapter.py verify-ack --output NEW` rechecks local custody without connecting.
6. Root may explicitly call `adapter.py acknowledge --output NEW` after preservation. This joins the exact remote receipt, checks terminated owners, marks it received, and immediately cancels shutdown arming. It never requests shutdown.

`PASS_COMPLETE_RUNTIME_RETRIEVAL` means complete custody only. The field
`operation_returncode` distinguishes successful readback from an experiment
failure. Even successful readback is not a numerical/performance claim.

## Offline verification

`test_adapter.py` covers exact generated bootstrap/collector/ACK anchors,
one-session counts and counter types, v2 evidence limitations, identical bounds,
portable file pins, and canonical paths. The tests do not simulate an SDK or
prove native correctness. The actual dense local package preparation exercises
the real compile/admission/evidence joins independently of these unit tests.
