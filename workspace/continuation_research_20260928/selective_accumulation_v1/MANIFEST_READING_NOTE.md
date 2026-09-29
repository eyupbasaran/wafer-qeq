# Inherited descriptive metadata

The frozen ABI30 manifests retain parent descriptive fields
`dimension_only_native_adaptation: true` and the old operator wording. These
fields describe the ABI29 lineage and are not accurate descriptions of the
ABI30 arithmetic-policy change. They must not be used as evidence that the new
native module is only a dimensional adaptation or always uses compensation.

The authoritative ABI30 interpretation is the exact source inventory and diff,
ABI30, policy_id/policy_name, compiler_params.accumulation_policy, source_changes
and the independently reviewed dispatch/reset rules. Policy0 is all-compensated;
policy1 uses ordinary Hp and compensated true-checkpoint Hq. Inputs, controller
equations, requirements and timing boundaries are unchanged; finite-precision
Hp arithmetic is deliberately changed in policy1.

The frozen manifests and hashes are preserved. This note corrects their reading
without changing source or hiding their historical fields. Admission relies on
explicit policy identity plus actual source/ELF/runtime evidence, not those two
inherited descriptive fields.
