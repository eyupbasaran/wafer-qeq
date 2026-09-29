# Frozen host and independent saved-output gate

Status: ready for parent review and the parent's single approved device operation. This unit made no network, compiler, SDK, simulator, H-product, solver or reference calls.

## Fixture

`host/build_fixture.py` performed one input-only repack of the pinned prior native192 archive. It copies the nine matrix arrays without type/bit changes and the three frozen global input vectors as `global_rhs_bits[192,3]`. The derivative has exactly ten arrays, with no expected prefixes, outputs or reference arrays. Matrix geometry/capacities remain 192/8x8/200/24/24/3.

- Original arrays SHA: `9a1ba08d3076c099774994467beb814ed9c7b08c318a9ebd5845805d6ee01d18`.
- New manifest SHA: `986a11f4943a023ad6eab6951b898bf2689b62d4e3cb5eac0d2024b4fe352ae4`.
- New arrays SHA: `437c7a61f8e975e0d5d4b37f73ac4b47177e73fb2c9ca5751f0460e482e6a4ff`; 31,892 bytes.

Build receipt `host/build-v1/result.json`: one child, 0.1862008 whole wall seconds, 0.171875 CPU seconds, exit0 and known termination.

## Runtime contract

CLI: `simulator_driver.py --name BUILD --fixture HOST/evidence-v1 --output NEW_RUNTIME_OUTPUT`.

One trace-suppressed SDK session, six callback-completed host launches of `start`, in the fixed sequence `s,t,q,s,t,q`. Matrix fields are uploaded once and echoed before/after all calls. Native16 echoes use the established low16 mask; all FP32 and application u32 fields compare all bits. The host never uploads native `x_tx_buf`.

Before every call, config/row input are echoed and six writable observation arrays receive and echo host A5 poison. Device-boundary receive slots must subsequently contain DEAD poison. Repeated inputs must reproduce prefixes and outputs exactly. The driver checks protocol counters, full input distribution, finite arithmetic outputs and root clocks; it does not execute a numerical oracle.

Complete output: 14 raw records, 225,536 u32-sized staging words, 267 recorded SDK operations and 542 host-stage messages. There are 23 after-call observation fields. Raw files and completed fields remain captured on exceptions; stop is attempted exactly once after successful construction, including a failed constructor-end receipt. No retry or second runtime session is used.

## Independent saved audit

`audit_saved.py` imports no runtime driver, candidate carry implementation or arithmetic producer. It binds the original input archive, the input-only derivative, and the already qualified canonical state evidence:

- `native_checkpoint_v1/host/evidence-v1/states.npz`: `7ab4716292a1edba7a75e3102d2418669eb0b9435a0b91aae2f5eafad063df00`.
- Its qualification result: `f4325724e9425bda3104c72fdfba1f28aa82d72ee826a7aa94f5e3aa62f1668a`.

All 18,432 prefix and 1,152 final-output words are compared. Prefixes are interleaved `[sum0,c0,...]`; east messages are explicitly mapped as `{tag,sum[24],correction[24]}`. Every east/west packet payload, tag and boundary poison is independently checked, as are all64PE counters, q gathers and transpose words. Duplicate NPZ members, unknown arrays/files, wrong shapes/types, altered hashes, incomplete captures and wrong operation order are rejected.

Times use only root(7,7): `0 < READY < Q_READY < DONE < 2^48`. The first interval includes preparation/transpose/q gather and Q_READY gather. The second includes Q_READY release, ordered arithmetic/return and DONE gather. Their sum is the complete instrumented interval. They are not isolated communication/arithmetic costs and have no wrapper subtraction.

The parent must separately authenticate package/retrieval, process termination, trace suppression and all stored ELF roles/memory. This saved parser alone does not establish those infrastructure facts. It establishes fixed-input Hq, not a complete checkpoint, solver or hardware result.

Proposed parent invocation, inside the preserved single-child watchdog:

```
local_once.py --output NEW_AUDIT_LAUNCH --limit 60 audit_saved.py --evidence-root DEVICE_EVIDENCE --fixture-root HOST/evidence-v1 --driver-sha256 9a7324cebc98c8f10d0cc63c342ce7df176448856fc941bd44ca202d83af0203 --output NEW_AUDIT_OUTPUT
```

No actual saved-device audit has been invoked by this unit.

## Tests and source freeze

`tests-v1` preserved a fake-noop failure: unuploaded native buffers were absent from the fake SDK rather than initially allocated. All other groups, including real input/state custody binding without H products, passed. The original test source is retained in `draft-v1/test_host.py`. Only synthetic-memory initialization was corrected; no production code or numerical contract changed.

`tests-v2` passes all14 groups. Coverage includes the actual driver through a fake SDK into the independent saved auditor, every observation's bit/type/shape mutation, swapped prefix layout, packet and clock corruption, poisoned no-op, partial read capture, load/launch/stop failure, constructor receipt cleanup, int/string compiler parameter normalization, output/operation closure, duplicate archive members and read-only existing input/state binding. The binding check passed in both test invocations; neither computed any H product.

Tests-v1: 0.5990811 whole wall / 0.578125 CPU seconds. Tests-v2: 0.5669599 whole wall / 0.53125 CPU seconds. Including the input repack, these three bounded children used 1.3522418 whole wall / 1.28125 CPU seconds. All are known terminated.

Frozen hashes:

- Driver: `9a7324cebc98c8f10d0cc63c342ce7df176448856fc941bd44ca202d83af0203`.
- Auditor: `d51c9ee99eb94ca5fbd2575b8fa77649a93bb2f06da043f81911832a900afb7b`.
- Builder: `dc3cfc35d5932e280a2cbd9ac053fdb56e146d21985566edcb0233a68a9b1141`.
- Final tests: `6aa2cc4208e33100ad22143fd43f97eca2fd83bf166ad2ec287a76a6055fed95`.
- Tests-v2 receipt: `9f34f797026b19026510799f1e5873ae6ecd4a3ec9367ea3a023f42b18aa4852`.

No predecessor source, fixture or evidence was modified.
