# Actual ABI30 paired preparation: independent closure review

Decision: **GO for the frozen paired experiment, subject to root-owned runtime
custody and independent terminal acceptance. No blocking preparation issue was
found.** This review does not establish numerical success or a speedup.

The review occurred while root reported policy 0 already running. It inspected
only preserved local source, compile/admission and preparation artifacts. No
native outcome, runtime output, reference archive, SDK or remote state was
accessed. Both preparations were reported by root as completed before outcomes;
local file timestamps are not being treated as proof of that chronology.

## Exact evidence closure

The prospective binding was verified against the externally supplied SHA-256:
`6997de9aaa47561cc1d646aec77a4c27af95239aefbf8370d9b723ab9482d98f`.

| Artifact | Policy 0: all compensated | Policy 1: ordinary Hp, accurate Hq |
| --- | --- | --- |
| Actual admission SHA-256 | `17fc6daabc47b54bd29cc29bbc8a09fd83923baba0133d588cdf5ac5fe9af8fe` | `26e33f5e5f195afd1b461373960f583e75fe5e9fbe335dbd409f7469f00ad4a0` |
| Runtime archive SHA-256 | `5f9f401d61cf092c6aa169f2cbca7352e1d637161dfe4fe0af7c57597d53900e` | `785cbe705db8823227d2c0a15a5d89217be6d4956cdd31295203a1d9d7fa03fa` |
| Archive bytes | 2,101,022 | 2,126,457 |
| Closed payload files | 82 | 82 |
| Actual compute / auxiliary ELFs | 35 / 14 | 35 / 14 |
| Maximum low section / load end | 42,656 / 42,656 | 43,264 / 43,264 |
| Verified zero arithmetic-status objects | 35 × 32 bytes | 35 × 32 bytes |

Read-only checks joined both actual admission evidence trees, compile receipts,
ACKs, source/static proofs and preparation records. Every payload file was
hashed and compared with its frozen manifest. Both compressed archives were
opened in memory; their unique closed inventories, regular safe members,
manifest content and every member hash were checked. No archive was extracted.
The source/input bindings agree with the two exact frozen candidate manifests.

The checked preparations are `selective_runtime_allcomp_v1` and
`selective_runtime_selective_v1`. Their bootstrap hashes are respectively
`5116b353ec90ba3b713f652f4e13eede7a8eb2a656908aeeb88ca0ecac661130` and
`0187dd0f09f71432011765dc92738e288d7fecb702dd27426ee9cccd978d71e6`.

## Comparison fairness

- Both policies have the same 44 source files and identical cold chi/B inputs,
  matrix archive, atom ordering, 5×7 ownership and 105-row complete problem.
  The sole compiler-parameter difference is `accumulation_policy=0/1`.
- The same complete cold controller, physical-mode-0 communication and
  transpose are retained. Limits remain 200 updates, 400 H applications,
  checkpoint period 16, online residual tolerance 5e-7 and scaled neutrality
  tolerance 2^-24. The frozen independent numerical auditor is unchanged in
  its endpoint/product mathematics.
- Both packages contain identical driver, contract, supervisor, provenance
  checker and binding bytes. Each requests one input upload, one cold native
  entry and the same 85-read capture. Only the method input and matrix archive
  are NPZ payloads. No reference charges or host-matrix archive are packaged.
- Timestamp placement is unchanged. The complete root-cycle bracket is the
  comparison metric and charges common selector/controller work. The narrower
  H bracket begins after the selector latch, so it must not substitute for
  complete-solve timing.
- Both arms have the same 3,600-second runtime bound and 4,800-second complete
  operation reservation. The instance, boot, deadline, output caps and
  publication/retrieval/ACK bounds are identical.

The all-compensated ABI30 control is necessary for policy attribution. Also
compare any accepted selective result against the preserved ABI29 accurate
control (3,708,288 root cycles). Beating an overhead-bearing paired control
alone would not establish an improvement over the best existing implementation.
Report updates, checkpoints, restarts and endpoint margins beside cycles;
changed convergence can erase a cheaper Hp operation.

## Remaining limits

The ELF audits establish stored-image and initializer properties. They do not
prove dynamic stack safety or compiled arithmetic semantics. Root must complete
the actual process/receipt/ACK/fatal-error joins, and the frozen local auditor
must independently accept each terminal result. A capped or rejected solve is
an outcome, not a speedup. No thresholds, checkpoint frequency or input changes
are justified by this review.

The candidate manifests retain inherited parent-description fields such as
`dimension_only_native_adaptation` and the old operator wording. The explicit
ABI30 policy fields and reviewed actual sources define this experiment; the
inherited descriptions should not be repeated as literal ABI30 claims.

Verification operation: local process/network-blocked import and read-only
closure checks, exit 0, 1.612 seconds. The only new file from this review is this
note. No preparation, compiler, native run, numerical audit or reference solve
was performed by the reviewer.
