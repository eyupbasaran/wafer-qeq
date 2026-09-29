# Prospective selective-accumulation numerical auditor

Local only. This auditor and the independent KKT reference must never enter a
remote payload. No solver or reference computation was performed here.

The implementation authenticates the accepted ABI29 auditor and mechanically
changes only the policy-specific contract/bindings, ABI fields and transfer
census. Nineteen arithmetic, endpoint, product, operand and clock functions have
identical ASTs to the frozen parent. The exact gamma117 empirical product gates,
original-order endpoint normalization, thresholds and conditional replay remain
unchanged. No universal Neumaier theorem, full-recurrence replay or new compiler
division/sqrt qualification is claimed.

The added gate requires all 35 PEs to report these terminal `arith_status` words:

- Policy 0: `[0,H,1,1,0,H,1,0]`.
- Policy 1: `[1,H,1,1,K,C,0,0]`.

Here K is the independently checked Hp/update count and C the Hq/checkpoint
count, with H=K+C. Initial arithmetic status must be zero. Nonaccepted source
error outcomes remain nonacceptance, with their raw arithmetic status retained.
The full contract preserves 85 D2H calls and all 66,080 widened raw words.

## Root prelaunch binding

The auditor is frozen now; actual compilation/admission evidence does not yet
exist for both arms. Root must create one fresh local binding after independently
reviewing both actual compiles and before observing either runtime outcome.
No value is selected from a returned runtime result. Required top-level fields:

```
schema: "cho105-selective-prospective-auditor-binding-v1"
status: "PASS_ROOT_REVIEWED_PRELAUNCH_BINDING"
audit_source: {bytes, sha256}                 # exact current frozen auditor
parent_audit_sha256: ...                     # frozen ABI29 parent
portable_contract: {bytes, sha256}           # frozen ABI30 contract
local_reference_sha256: ...                  # immutable local reference
runtime_outcomes_observed: false
policies:
  "0": <arm binding>
  "1": <arm binding>
```

Each arm binding has exactly these keys:

```
accumulation_policy                         # integer 0 or 1, never boolean
source_manifest_sha256
admission_sha256
static_audit_sha256
source_review_sha256
compile_receipt_sha256
compile_ack_sha256
source_pins                                 # kernel, SpMV, allreduce PE/layout
```

Both manifests, the four common source pins, portable contract, parent auditor
and reference are already hard-pinned in `audit_terminal.py`. Only the actual
admission/compile/static/source-review hashes are supplied by the root binding.
The caller passes the exact binding SHA independently on the command line; the
file is not discovered from returned evidence. The binding also names this
already-frozen auditor, avoiding a circular source-hash dependency.

CLI:

```
audit_terminal.py --accumulation-policy 0 \
  --binding ROOT_PRELAUNCH_BINDING.json --binding-sha256 EXACT_ROOT_BINDING_SHA \
  --admission ACTUAL_ADMISSION.json --admission-sha256 EXACT_ARM_ADMISSION_SHA \
  --capture RETRIEVED_OUTPUT --fixture RETRIEVED_FIXTURE --output FRESH_RESULT.json
```

Use policy 1 for the selective arm. A wrong policy, opposite admission/session,
stale source pin, changed binding or inconsistent arithmetic census fails closed.
Root must still join the actual process, source/ELF, host-session, retrieval and
ACK evidence before reporting simulator acceptance. This module grants no native
or publication claim by itself.

## Tests and reporting

The first bounded local test operation passed in 1.108 seconds. Its 46 outer
groups include the parent's 21 numerical/raw-wire mutation groups for each arm,
all 19 unchanged-function AST checks, every arithmetic-status-word mutation,
wrong-policy and root-binding mutations. Network and process constructors were
blocked. All fabricated captures are explicitly synthetic and cannot serve as
native evidence. See `FREEZE.json` and `tests-v1/result.json` for exact identities.

Numerical acceptance is separate from performance comparison. Root's prospective
comparison rule requires reporting both the matched ABI30 control comparison and
the strongest accepted accurate control: the minimum of the preserved ABI29
3,708,288-cycle result and the new ABI30 control if accepted. The 10% follow-up
threshold applies to that strongest baseline. Selector overhead in a slower
new control cannot be counted as a genuine improvement over existing results.
