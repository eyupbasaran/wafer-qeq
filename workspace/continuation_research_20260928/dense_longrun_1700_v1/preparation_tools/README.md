# Root-only long-run preparation inputs

`builder.py` is a pure source module. It reads no files, has no CLI, imports no
scientific module, and writes or launches nothing. This folder contains source
and instructions only; the builder author has created no actual trust/window,
intent or payload. Existing admission, source, build and correctness contracts
remain unchanged.

## API

Authenticate this builder's frozen source identity before importing it. Root then
reads the existing actual admission using the reviewed filesystem reader and calls:

```python
plan = builder.build_plan(admission_raw)
```

The function rejects anything except the exact 297,807-byte admission at SHA-256
`b03119a35a18662d3266cf237ad3048d60cbfb104b73fcbfa7eb1bc190bd0ef6`.
Its return value contains:

- `scientific_pairs`: 2,047 `(payload_alias, workspace_relative_origin)` tuples;
  1,004 returned sources, 1,018 returned build files, 17 published evidence files
  and eight admission/candidate/portable/fixture extras.
- `producer_pairs`: 17 local producer aliases/paths. Historical compile producers
  use `experiment_control_v2`; transport helpers remain separate. Every producer
  has both its exact admitted size and SHA pinned.
- `expected_scientific`: exact size/SHA identities for all 2,047 aliases.
- `trust_raw`, `trust_sha256`: deterministic metadata-only provenance bytes and
  their SHA. Root must freeze this result independently before it is used.
- Frozen adapter, metadata-contract and filesystem-reader paths and identities.

The trust bytes contain the existing admission, assembler, source manifest,
portable freeze and all fifteen historical producer identities. They contain no
runtime authority, source changes, numerical solution or success assertions.
No absolute host path, boot, IP, duration or date is inferred by this builder.

## Root preparation and execution sequence

The user has extended the research deadline to **2026-09-29 14:00 UTC**, equivalent
to 17:00 Europe/Istanbul, and authorized one long full-3000 attempt after advance
notice. Root still owns the actual advance notice, current boot/process checks,
fresh operation name, explicit duration and independently frozen authority record.
The builder does not create or substitute for that record. Reserve the unchanged
outer contract's runtime plus 1,635 seconds before the deadline; the bound is not
a prediction of convergence or completion.

After independently authenticating the returned plan and unchanged adapter,
root uses its ordinary keyword interface:

```python
adapter.prepare(
    workspace_root=workspace_absolute,
    scientific_pairs=plan['scientific_pairs'],
    producer_pairs=plan['producer_pairs'],
    window_raw=root_authorized_window_bytes,
    window_sha256=root_frozen_window_sha,
    trust_raw=plan['trust_raw'], trust_sha256=plan['trust_sha256'],
    output=fresh_absolute_job_directory)
adapter.prepared(fresh_absolute_job_directory, root_frozen_window_sha)
adapter.launch(fresh_absolute_job_directory, root_frozen_window_sha)
```

`output.name` must equal the fresh authorized `job`; namespace is exactly
`/home/ubuntu/<job>`. Preparation authenticates actual producer and scientific
bytes through mapped-reader closure and packages those same cached bytes. A
successful source plan is not a substitute for that actual verification.

There is one launch. If the launch transport is uncertain, preserve its capture
and use observation/retrieval; never call launch again automatically:

```python
adapter.collect(job_directory, root_frozen_window_sha, progress=True)
adapter.collect(job_directory, root_frozen_window_sha, progress=False)
adapter.acknowledge(job_directory, root_frozen_window_sha, verify_only=True)
adapter.acknowledge(job_directory, root_frozen_window_sha)
```

ACK follows complete verified terminal retrieval, including terminal failure
evidence where applicable. It acknowledges preservation, not scientific success.
Post-deadline retrieval/ACK using the same operation is recovery only; no new
scientific work or window is authorized by these calls. Do not overwrite prior
job, launch, retrieval or ACK evidence.

## Independent release path after terminal readback

Root authenticates the saved receipt, manifest, process/boot identity, owned
termination/fatal/timeout/descendant records, unchanged package/build, trace/log
limits, deadline and actual ACK. These outer observations remain mandatory.

For a complete clean `output/` session, use the unchanged local ABI27 metadata
contract's `verify_session` with `TreeReader`/`MappedReader`, the actual admission
bytes and externally frozen trust SHA. Authenticate the original
`I/raw_audit.py` and `I/endpoint_audit.py` (`I` is
`continuation_research_20260926/resident_integration_v1`), their existing pinned
dependencies and original local reference. In one separately captured bounded
local audit, the existing function is:

```python
raw_auditor.audit(returned_directory / 'output',
                 workspace / I / 'portable-v1' / 'fixture', 'dense')
```

Keep the reference/oracle and numerical auditor local; never add them to the
scientific payload. No reference is recomputed or solver rerun by this builder.
Freeze the saved audit result identity, then use the unchanged contract's
`classify_audit(raw_audit_bytes, externally_frozen_audit_sha, session_metadata)`.
Require `online_and_independent_endpoint_pass is True` and the valid accepted
reason, together with the independent outer custody checks. Raw readback `PASS`
alone is insufficient. Iteration cap, zero-RHS failure and reported errors stay
nonacceptance. Do not weaken the original thresholds, H/update caps or timing.

The original 28-D2H protocol reads only 16 CSR value/column entries per owner,
plus complete row pointers/tags. Do not convert its static proof into a full
loaded-CSR persistence claim, or its endpoint checks into full intermediate
arithmetic certification. Neither successful completion nor this first larger
endpoint alone establishes a performance gain or publication-ready contribution.
