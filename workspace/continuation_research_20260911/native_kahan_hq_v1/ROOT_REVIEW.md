# Root launch review

11 September 2026, 17:00 UTC. This is a prospective decision before the first
network connection for this namespace. Preserve all prior evidence.

## Scope

Proceed with the bounded operator experiment in PLAN.md. Root has reviewed the
native wrapper, arithmetic and live transfer callbacks, retained collective
callback/resource context, driver, input-only fixture builder, independent saved
auditor and transport. Independent resource/lifetime review found no remaining
blocker. Native compiler and simulator behavior remain unqualified until this run.

The local source suite passes 10 groups (root receipt in source/tests-root-v1),
the driver/auditor suite passes 14 tests (review/tests-v2), and the transport suite
passes 25 tests (transport-tests-v2). These checks perform no H products, native
compile or simulator execution. The supplemental protocol model checks 2,301
states and 256 seeded schedules; it does not establish fabric correctness.

The fixture contains only exact matrix/input bits. Expected prefix/output states
remain local. Six fixed calls are s,t,q,s,t,q in one binary/session; repeated calls
test state reset, not statistical independence. All raw numerical and protocol
observations must pass the separate saved audit before timing is accepted.

## Reviewed identities (SHA-256)

- PLAN.md: 0419e535f02c72c8b8d79b5c8a9e6f84071949134e1b6dd50e5dcee0af1631e7
- kernel.csl: eab5ce3a357e4863aadd37f09f1066933039e6cf64071459d7bb789b68fd9b74
- hypersparse_spmv/pe.csl: f76c2e93bc265aed4e2050bbd12376e0e12035fe557e742515ee0cf21060b165
- layout.csl: 14c99833def0b4c2b6fd95f9695ef11ff0e3afbb8f3e5f88274f0f3b21561eae
- simulator_driver.py: 9a7324cebc98c8f10d0cc63c342ce7df176448856fc941bd44ca202d83af0203
- review/audit_saved.py: d51c9ee99eb94ca5fbd2575b8fa77649a93bb2f06da043f81911832a900afb7b
- launch_tiny.py: 0b8d0e9fbab66265ba5a9cb072cf324334c0624212163d0816960982ce453885
- remote_runner.py: 8a7147ccff03f66c9ca5a60e5db5130cd3db808309c19feac5d189daae391b32
- elf_gate.py: 49df3b3eaf1e47b7933bd6ad32165ce3614421e932f6b7c0f27b308e6accfa21
- input-only manifest: 986a11f4943a023ad6eab6951b898bf2689b62d4e3cb5eac0d2024b4fe352ae4
- input-only arrays: 437c7a61f8e975e0d5d4b37f73ac4b47177e73fb2c9ca5751f0460e482e6a4ff

## Operation and interpretation

Freeze a fresh package with deadline 2026-09-11T18:00:00Z. Root launches one SSH
connection to the already authorized VM and one bounded compile followed by at
most one simulator session, conditional on host/package/ELF gates. Exact scope,
limits and namespace are in PLAN.md and the frozen gate. No automatic retry,
cleanup, physical execution or full solver campaign is allowed by this decision.

Accept total and two phase intervals only after the independent audit passes.
They include protocol/observations and omit PRECHECK, host transfers and final
DONE release. Do not subtract old wrapper times, call phase intervals pure
compute/communication, or use earlier ordinary/Neumaier costs as an
accuracy-matched speedup denominator. A failure closes this namespace and is
diagnosed from returned preserved evidence.

## Frozen package and dispatch

The package froze successfully with 14 manifest entries (plus its manifest),
93,434 compressed bytes, SHA-256
d7438c4e40634a656b0fa71ebbc38275d854cfbf0025b410fff9f53b3c90524a.
Its entries are eight CSL files, driver/runner/ELF gate, two input-only fixture
files and gate.json. The root source receipt reports exit 0, known termination,
0.2311394 wall / 0.21875 CPU seconds; all 10 test groups pass.

The exclusive launch began about 17:00:24 UTC. Its sole SSH process reported
authenticated package acceptance and bounded runner dispatch. This entry alone
does not establish compile, runtime, arithmetic or timing success; see returned
launch and independent audit receipts for closure.
