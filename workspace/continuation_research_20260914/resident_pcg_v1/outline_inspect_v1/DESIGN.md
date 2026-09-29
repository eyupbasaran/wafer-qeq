# Isolated outlining of pilot_inspect

## Question and scope

Does emitting `pilot_inspect` as a separate function reduce the resident pilot's
total allocated code/data enough to justify further memory work?

This is an implementation diagnosis. It is not a research novelty claim, a
solver result or a predicted speedup. No compilation or runtime has occurred
for this candidate. The previous pilot_reduce ablation saved only 0--196 raw
code bytes and failed linking; it is not included in this candidate.

The only source change is:

```csl
noinline fn pilot_inspect(value: f32) f32 {
```

The function body and every caller remain byte-identical to the original
pilot. Removing the nine-byte prefix restores both original source hashes.
The new selected-grid source contains exactly one noinline function.

## Why this helper

The original fragment has nine direct textual calls to pilot_inspect, and no
separate .text function symbol for it appears in the four captured pilot
objects. These facts do not count inlined machine-code copies or predict a
saving. They identify a shared source-level checking boundary worth isolating.

pilot_inspect and its pilot_regular/pilot_error helper chain contain no DSR
operations, scratch-array accesses, asynchronous launch or escaping local
pointer. In contrast, pilot_add and pilot_mul contain explicit DSR-backed
arithmetic. This first experiment leaves their call boundaries unchanged.

The new f32 argument/return boundary can still alter register allocation, stack
use and cycles. Source checks alone do not qualify those effects.

## Preserved contract

- Both signed zeros and normal FP32 values return with unchanged bits.
- Nonzero subnormals, infinities and NaNs return positive zero.
- Each invalid input calls pilot_error once. Its counter increments only when
  below 65,535; values already at or above that threshold remain unchanged.
- Inspection in pilot_reduce remains before constructing the collective error
  lanes. Every collective, arithmetic expression and callback transition stays
  in its original source position.
- All exports, diagnostic arrays, scalar counters, thresholds, matrix data,
  native communication modules and scratch declarations remain unchanged.

Thirty-five local tests passed, including the eight unchanged inherited source
checks and eight unchanged consensus-model tests. The new integer bit-pattern
specification checks 22 patterns against five counter states (110 cases).
The tests read the actual new kernel. No test executes CSL or proves compiled
FP32 calling-convention behavior.

## Measurement and decision rules, fixed before compilation

The proposed diagnostic has four full-kernel owners, 0/41/519/999, on the original
40-by-25 layout; the other 996 PEs are inert stubs. This grid must never execute.
Its purpose is to preserve selected per-owner compile properties while bounding
the diagnostic. It cannot establish full-grid runtime behavior.

Compare against the original pilot objects from memory_probe_v1/paired-v1,
not the pilot_reduce variant. For each owner, account for every allocated raw
section, including any newly emitted helper code, data and BSS. A smaller
barrier_done function or the appearance of a new symbol is insufficient.
Verify all nine frozen matrix-array payloads, required ABI symbols and unchanged
static declarations. Treat unexpected missing state or storage as a failure
requiring explanation rather than as an optimization.

Decision rules:

1. If all four selected full kernels link and pass the existing prospective
   static gate (allocated endpoint at most 48,128 bytes), the candidate can be
   considered for a separately scoped full-grid qualification. It is not yet
   accepted for scientific execution.
2. If linking still fails, continue this hypothesis only if net raw allocated
   storage drops by at least 2,048 bytes on every selected owner with no
   unexplained state/scratch change. This threshold is an engineering triage
   rule, not a significance test or a prediction of linked fit.
3. Otherwise retire this isolated change as a practical memory intervention.
   Do not accumulate it or launch further flag combinations automatically.
4. Preserve all failed attempts and report unfavorable owner results. An
   unsupported compile or missing object leaves the hypothesis unmeasured;
   it is not a saving and triggers no automatic retry.

Raw ET_REL section totals are not final linked endpoints. A 2-KiB reduction
would justify investigation, not demonstrate fit or publishability. Even a
linked fit still needs dynamic stack, exact numerical behavior and runtime
validation on a full real grid before any performance comparison.

## Candidate identity and custody

| Artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| Original kernel | 43,552 | dcdb969c41d1a81ca30e58a798399feede682db2f41b35f3f9df9ca2d876b278 |
| New kernel | 43,561 | b15469775a2416d2b61ebaaf1c26607dd7d8cfd2af7556e4c218981a968d62fa |
| Original fragment | 16,363 | 9c9730ae64f6921f2135f24d664327bf3d0d5ca661e5eb7537c6659382ed508c |
| New fragment | 16,372 | 8491c90caad0d19140d776a5c5f15979c8431d476b5f1c22c8de7fec67e677e6 |

Of the 1,010 source files, only kernel.csl differs. The outer manifest describes
the new candidate; source/source-manifest.json remains unchanged parent-lineage
evidence. Source lineage is the paired retrieval receipt9ff9a02d...; current
guard custody is the later outline-reduce receipt175664a3.... These must not be
confused during a future handoff.

Proposed remote scope, pending explicit approval: one SSH to
ubuntu@13.60.206.150 with crbrs.pem and ConnectionAttempts=1; fresh namespace
`/home/ubuntu/qeq-resident-pcg-outline-inspect-20260914-compile-v1`; at most one
compiler invocation, limited to240seconds. No simulator, science, retry, cleanup
or shutdown. No previous namespace may be overwritten. Existing guard custody
must be verified before the new job begins.
