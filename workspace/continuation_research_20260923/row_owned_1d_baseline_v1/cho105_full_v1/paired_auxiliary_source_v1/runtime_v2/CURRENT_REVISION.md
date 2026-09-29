# Final reviewed correction state

`derivation.json`, `changes.diff`, and `source-capture-v1` preserve the initial
additive draft. The first full actual-preparation test (`tests-v1`) exposed the
same two-key/five-key mismatch in the independent ELF replay after the corrected
driver preflight passed. The current `derive.py` and `prepare_outer.py` therefore
also pass the exact authenticated five string parameters into the unchanged ELF
auditor. `tests-v2` passes all three tests, including complete actual preparation,
all-ELF/CSR replay, generated control imports, prior admission and payload checks.
The current generator's `outputs()` byte-equality test passes for all current
generated source and copied fixture files.

Final source SHA-256 values:

- driver.py: `7db28425aea7d7d48e06853c8e54c337987a597680805a5b15f2f7b9d5b46d53`
- prepare_outer.py: `177cb07ccac30d5748f44a8583b86c4917725b1ce84adc074c23ef2ae9d70315`
- finalize_outer.py: `71e9c7c0a9a8bad2c08b670c9cb81024a3aba3a9e8a4843a5bb7d380a6af4312`
- derive.py: `20ccfaab8897b70b5015d1a3912b5b1067e20628c3c97182e91518d47a3dec68`
- test_integration.py: `932a39ee2d86a4b3c6ab816a9bf8873a364ed2058a9dbb8500189272e53e1978`
- tests-v2/result.json: `efacae1cbb2a347556b87133eca409bbb8acfb4cc71946d020be7672dd28c290`

The same-depth `runtime_control_v2_local_staging_v1` directory is a local-only
integration artifact marked DO_NOT_LAUNCH. It has no runtime intent or execution.
Use only a separately prepared `runtime_control_v2` for any later root-authorized
operation. No original v1 file, fixture, failure capture, candidate or compiled
artifact was modified.
