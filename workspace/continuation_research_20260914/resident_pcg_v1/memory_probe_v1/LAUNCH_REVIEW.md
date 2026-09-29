# Paired memory probe: local preparation and pending launch

Historical prelaunch review. The user subsequently approved this exact operation,
and paired-v1 completed. See OUTCOME.md for the measured result and current state.

The baseline and failed pilot source trees are preserved. The two selected
variants retain all 1,000 PE assignments and the real 40 x 25 parameters.
Owners 0, 41, 519 and 999 retain the original full kernels. Other PEs carry inert
compile-only stubs; this grid cannot be used for a simulator/runtime session.

## Readiness checks

- 66 local tests: 65 passed; one Windows symlink-privilege skip.
- Selected baseline endpoints authenticated from prior linked evidence:
  owner 0: 41,648 B; 41: 43,392 B; 519: 43,616 B; 999: 42,256 B.
- The baseline's selected matrix payloads and complete allocated-section
  footprints must match the original before the pilot compiler is invoked.
- Maximum two ordered compiler invocations, 240 seconds each, no retry.
- Maximum 64 selected-owner object snapshots / 64 MiB per case.
- Stubs and unrelated objects do not consume the snapshot storage quota.
- Return bound: 8,192 files plus receipt; 512 MiB unpacked / 192 MiB compressed.
- All old source files and transport modules remain preserved.

## Launch boundary

Safety review rejected process creation twice. Between reviews, read-only checks
established the same authorized VM and source lineage. The second review still
required explicit user approval for the modified project payload and destination.
No SSH or diagnostic compiler was launched. No paired-v1 intent/capture namespace
was created by the rejected commands. Do not use a workaround or retry without
the required approval.

The latest AWS read-only status returned running instance
`i-05427334d0e0bf830`, region eu-north-1, public IP `13.60.206.150`.
Each selected source tree contains 1,008 files identical to files already
preserved from that VM, plus a changed layout.csl and a new stub.csl. The new
diagnostic runner, selection provenance and JSON manifests contain project
diagnostic scaffolding. No credentials, unrelated files or new dataset are
included in the intended package.

The exact intended launch is documented in probe_once.py:
one SSH connection using crbrs.pem to ubuntu@13.60.206.150; fresh namespace
`/home/ubuntu/qeq-resident-pcg-memory-probe-20260914-paired-v1`; compiler-only
baseline then conditionally pilot; runtime/science/cleanup/shutdown all zero.

## Interpretation and next action

After approval and a completed retrieval, compare matched sections and symbols.
Report ET_REL snapshots as pre-link diagnostics, not final memory use or measured
overflow. Four-owner fit cannot qualify all 1,000 PEs. Prioritize the measured
dominant code/data contribution before selecting an optimization. No speedup,
numerical solver qualification or scientific result follows from this preparation.
