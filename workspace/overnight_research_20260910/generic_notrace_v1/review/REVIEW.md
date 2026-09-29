# No-trace control: independent prelaunch review

Decision: no concrete prelaunch blocker remains in the reviewed revision. The local tests pass; installed SDK acceptance, actual trace suppression and a completed simulator result remain execution gates.

## Reviewed identities

- `remote_runner.py`: `8b789f07b20f69b58ef4c8d5372f69f4743f7a57521d5e713cec821568377f46`
- `launch_tiny.py`: `9c858806db2dc1b279dd5c8483c22dfadb2e82a0f3f539723ee40183cdb641cc`
- `simulator_driver.py`: `f965185f1b53127ade4f3f2858f2b4a64428698cd51b23a169be75d6b999e3b5`
- `test_notrace_control.py`: `a6fa67e95e9f38c612b74790ea11a47f2b071ce99c6849524d123ca62f16ac0a`

Evidence: `test-results-20260909T220407830020Z/{result.json,tests.txt}` records 14 passing local tests. Earlier test attempts and their local fixtures remain preserved. Windows-only mock portability issues in the first test attempt were corrected; they were not remote failures.

## Checks and resolved concern

The driver differs from the accepted generic64 driver by exactly one constructor keyword, `suppress_simfab_trace=True`. Its validator and transfer contract are unchanged. A fake SDK verifies one session, one entrypoint launch and all thirteen actual baseline arrays round-trip unchanged. All baseline device/build files authenticate against the preserved retrieval manifest. No compiler is invoked by this control's bootstrap or runtime path.

Source inspection identified a process leak if trace monitoring raised between checking a file and reading its size. Root added exception-safe owned-process-group termination and reaping. The final regression exercises that race and passes. Tests also cover deadline refusal without process creation, normal success, the trace-growth threshold, TERM-to-KILL escalation, process-exit/kill races, post-completion trace-inventory failure, and rejection of any trace file despite a numerical PASS.

The retrieval segment was executed locally with tiny, explicitly substituted byte limits and fake output streams. It streams file hashing and archive output, excludes trace/oversized/over-budget payloads, records their hashes and exclusion reasons, and leaves source files intact. The selection budget is 256 MiB of payload; subsequently generated inventory/manifest metadata is additional. The inventory intentionally excludes the temporary directory. These details must remain explicit in claims about completeness and size bounds.

The [official SDK 1.3 API](https://cerebras-sdk-docs-130.netlify.app/api-docs/sdkruntime-api) documents the trace-suppression keyword. That older documentation and fake-constructor test do not prove installed 2.10 behavior. The 16 MiB check is a sampled termination threshold, not a strict quota. A termination-error receipt must never be described as confirmed process quiescence.

This review created only local tests/evidence under this new review namespace. It performed no SSH, SDK, compiler or simulator operation and establishes no device performance improvement.
