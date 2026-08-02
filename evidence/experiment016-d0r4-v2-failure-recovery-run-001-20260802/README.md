# Experiment 016 D0R4 v2 failure-recovery evidence

This directory is the compact Git custody set for the consumed D0R4 v2
`run-001` attempt. The byte-pinned receipt reports one compiler record with
exit status zero, but evidence inventory stopped at `source/out/out.json`
because that compiler-created file was group-writable. The attempt is
immutable and must never be rerun.

The failure-only repair authenticates the retained failure, not a successful
compiler observation. It does not establish compiler-output custody, target
compilation, F0 eligibility, chemistry, execution, timing, cycles, or
performance. Every authority field in `CUSTODY.json`, the recovery manifest,
the closure, both verification records, and the custody verifier is false.

## Vendored payloads

Exactly five payloads are committed here:

- `closure-inputs/verification-offline.json`
- `closure-inputs/verification-same-host.json`
- `recovery-seal/exp016-d0r4-target-compile-v2-run-001-failure-recovery-seal-v1.manifest.json`
- `closure/exp016-d0r4-target-compile-v2-run-001-failure-closure-repair-v1.json`
- `closure/exp016-d0r4-target-compile-v2-run-001-failure-closure-repair-v1.json.sha256`

`ARTIFACTS.sha256` covers exactly those five payloads. `CUSTODY.json` binds
their identities, the external artifacts, the immutable source and repair
identities, and the explicit failure-only result. Its rigid schema is
`provenance/d0r4/exp016-d0r4-v2-failure-recovery-evidence-custody-schema-v1.json`.

The two verification records are vendored under their logical recovery-seal
member names. The original diagnostic basenames were longer; their bytes,
sizes, and hashes are unchanged.

## External artifacts

The canonical recovery archive remains outside normal Git:

- `exp016-d0r4-target-compile-v2-run-001-failure-recovery-seal-v1.tar`
- SHA-256 `0d8f0e5ccef902dc69bd75dd4f8e89b846960169a78fef27bc71adc33fa10138`
- 1,853,440 bytes; exactly 80 canonical USTAR members

Its committed manifest binds 63 inventory-pinned campaign members and 17
compact inputs/controls. Exactly 18 retained campaign members have
group/other write bits, all and only beneath the compiler-created
`source/out` tree.

Other optional external byte checks are:

- raw non-authoritative quarantine tar: SHA-256
  `f8a11b521addee2fb423b15a4e98de803bf14cb4515e51c243034d4269599350`,
  952,320 bytes;
- repair bundle `wafer-qeq-d0r4-failure-closure-repair-v1-3fe3cf73.bundle`:
  SHA-256
  `a1b6679dd0208e916900659c29024a07ff55256c2e0cccde2ed2677f1f732d46`,
  3,189,769 bytes;
- superseded v1 source bundle `wafer-qeq-d0r4-target-source-v1-97c23abc.bundle`:
  SHA-256
  `d4525a4dbd3c9961236d884ef014cfb4f430b3308136e862ae51f31912b8dfe3`,
  2,948,429 bytes;
- consumed v2 source bundle `wafer-qeq-d0r4-target-source-v2-6505b9e3.bundle`:
  SHA-256
  `44eeaae331e86d991afdfbe2cf77b8ed2e108fb167708c9c650a168b84ce4b6c`,
  3,151,753 bytes.

The raw quarantine tar is an emergency preservation snapshot only. Hashing it
does not make it authoritative evidence.

## Read-only verification

Committed-only verification is deterministic and compiler-free:

```bash
python3 -I -B tools/verify_exp016_d0r4_v2_failure_recovery_evidence_custody_v1.py
```

Full local custody verification adds the external files when available:

```bash
python3 -I -B tools/verify_exp016_d0r4_v2_failure_recovery_evidence_custody_v1.py \
  --recovery-tar /path/to/exp016-d0r4-target-compile-v2-run-001-failure-recovery-seal-v1.tar \
  --raw-quarantine-tar /path/to/campaign-raw-nonauthoritative-v1.tar \
  --repair-bundle /path/to/wafer-qeq-d0r4-failure-closure-repair-v1-3fe3cf73.bundle \
  --target-source-v1-bundle /path/to/wafer-qeq-d0r4-target-source-v1-97c23abc.bundle \
  --target-source-v2-bundle /path/to/wafer-qeq-d0r4-target-source-v2-6505b9e3.bundle
```

The recovery tar is never extracted. The verifier stable-opens it, hashes it
in one streaming pass, and then checks every USTAR header, member payload,
padding block, order, mode, normalized owner/time field, and final record
padding in a second streaming pass over the same file descriptor.

## Release-tag custody

This evidence commit must be a one-parent child of repair commit
`3fe3cf7385a0a6e066465144ebb939e0a34ac5a9` with exactly the verifier's
11-path addition allowlist. The eventual annotated tag is
`private-d0r4-exp016-failure-recovery-evidence-v1`.

After committing, the exact tag message can be printed read-only with:

```bash
python3 -I -B tools/verify_exp016_d0r4_v2_failure_recovery_evidence_custody_v1.py \
  --print-tag-message
```

After creating the annotated tag and detaching the clean checkout, verify its
commit, parent, origin, file modes, exact diff, tagger, tag object, and message
with `--git-custody`. The tag object or a bundle containing it must then be
pinned externally; the unkeyed closure sidecar is not an external trust
anchor.

## Interpretation

The closure status `closed-quarantined-d0r4-v2-failure-only` means the retained
failure evidence was closed and published as a complete pair. It does not mean
the target compiled successfully. A new, prospectively frozen attempt is
required for any target-compile claim.
