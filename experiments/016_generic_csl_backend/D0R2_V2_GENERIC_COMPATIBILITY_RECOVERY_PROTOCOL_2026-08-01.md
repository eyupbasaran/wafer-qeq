# Experiment016 D0R2 v2 generic compatibility recovery addendum

Status: prospective, generic-only, non-runtime

Plan version: 2

Run: `run-001`

## Purpose

The frozen D0R2 v1 source remains immutable. Its authorized invocation stopped
inside the readiness consumer before campaign or claim creation because the
consumer required a legacy projection of the readiness producer's full lock
identity. It invoked no version probe, compiler, runtime, simulator, or WSE
process and did not consume v1 `run-001`. That fact does not authorize a v1
rerun.

This addendum defines a fresh v2 source, plan, campaign, claim, receipt, and
verification lineage. It repairs only evidence-protocol integration. The
independent CSL control program remains byte-identical to v1.

## Immutable history

The following remain historical and must not be rewritten or reclassified:

- `private-d0r2-exp016-compat-source-v1` and its commit, tree, and tag object;
- `provenance/d0r2/exp016-d0r2-generic-compat-probe-plan-v1.json`;
- `provenance/d0r2/exp016-d0r2-v1-preclaim-failure-record-v1.json`;
- `experiments/016_generic_csl_backend/d0r2_compat_v1`;
- the complete D0R1 predecessor object embedded in both plans.

The readiness producer remains
`waferqeq.exp016.d0r2-sdk-readiness.v1`. The unchanged version-probe filename,
bytes, and hash also remain v1 controls. Those interface versions are not the
D0R2 source-lineage version.

## Prospective v2 namespace

- branch: `agent/private-d0r2-exp016-source-v2`;
- checkout: `/home/ubuntu/wafer-qeq-d0r2-source-v2`;
- source: `experiments/016_generic_csl_backend/d0r2_compat_v2`;
- plan: `provenance/d0r2/exp016-d0r2-generic-compat-probe-plan-v2.json`;
- annotated tag: `private-d0r2-exp016-compat-source-v2`;
- campaign: `/home/ubuntu/wafer-qeq-evidence/exp016-d0r2-compat-v2/run-001`;
- claim: `waferqeq-exp016-d0r2-compat-v2-attempt run-001\n`.

The plan schema/version, receipt schema/version, and independent verification
schema/version are all v2. The newly introduced preclaim-failure interface and
closure interface remain their first schema versions, v1.

## Preclaim boundary

The plan binds the exact canonical preclaim rejection projection. It is
advisory, creates no campaign, consumes no attempt, returns exit status one,
records zero child/toolchain launches, and uses schema
`waferqeq.exp016.d0r2-preclaim-failure.v1`.

The runner must validate the actual readiness producer output, including all
11 lock-identity fields and its digest, under the exact continuously held lock.
Synthetic consumer-only fixtures are insufficient qualification evidence.

## Closure boundary

The plan binds the closure builder and JSON Schema as repository controls and
adds their SHA-256 values to the annotated-tag field order. A closure remains
nonadvancing and requires a successful receipt plus exact retained offline and
same-host verifier replays. A preclaim rejection or structurally valid negative
receipt cannot produce it.

The plan contains no future commit, tree, tag-object, closure-record hash, or
source-control hash. Source-controlled hashes are realized in the annotated
tag and receipt. The post-observation closure then binds the realized tag object
and evidence hashes, avoiding a dependency cycle.

## Qualification and authorization

Before any v2 execution, qualification must establish:

1. v1/v2 CSL byte identity and expected SHA-256/size values;
2. deterministic regeneration of canonical plan-v2 bytes;
3. immutable v1 provenance checksums;
4. closed preclaim and closure policies;
5. runner/verifier agreement on every v2 path, schema, version, repository
   control, and annotated-tag field;
6. compiler-free tests on Windows and Ubuntu;
7. a clean detached checkout with the v2 tag as its sole tag;
8. an absent v2 campaign and claim; and
9. two identical qualified standalone readiness scans with zero child launches.

Qualification does not itself authorize execution. A fresh explicit operator
approval is required after the exact v2 source commit, tree, tag object, plan
hash, qualification evidence, host, and command are disclosed.
