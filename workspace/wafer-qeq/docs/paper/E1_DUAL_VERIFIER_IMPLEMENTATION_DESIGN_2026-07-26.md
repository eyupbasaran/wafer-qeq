# E1 Dual-Verifier Implementation Design

**Date:** 2026-07-26  
**Status:** planning-only, non-authoritative, pre-implementation design  
**Target pulse time:** `2026-08-10T00:00:00.000Z`  
**Target query integer:** `1786320000000` POSIX milliseconds  
**Operational-freeze deadline:** `2026-08-09T23:59:59Z`

## 1. Authority boundary

This document is an implementation and validation plan. It is not an
operational freeze index, activation record, verifier report, evidence bundle,
or authority artifact.

In particular, this document:

- authorizes no NIST Beacon pulse, latest, target, future, certificate, or other
  endpoint query;
- authorizes no pulse capture;
- authorizes no seed or root derivation;
- authorizes no case/cohort/split generation;
- authorizes no chemistry or WSE solver execution;
- creates no authoritative API;
- does not relax any fail-closed condition in the E1 v2 amendment; and
- does not authorize implementation code to be created merely because the
  design is present.

No Beacon pulse endpoint was queried while researching or writing this
document. No seed, cohort, split, or solver operation was performed.

Any later network access requires a separately reviewed, source-closed capture
implementation and the prospective operational artifacts described below.
Any later authority activation requires the complete post-target gate in
Section 15.

## 2. Purpose

E1 needs to convert a future public NIST Beacon pulse into a defensible,
auditable input without leaving post-observation degrees of freedom. The
verification path must establish, from immutable raw evidence, that:

1. the candidate is the first pulse satisfying the prospectively frozen
   eligibility policy at or after the target time;
2. the candidate signature is valid under a prospectively frozen certificate
   policy;
3. the candidate output value is correctly recomputed from the exact signed
   fields;
4. the predecessor, candidate, and successor relations are valid;
5. two genuinely disjoint offline implementations independently reach the same
   result from the same evidence and policies; and
6. no compiler, case data, cohort generator, seed derivation, or solver is
   reachable until a separate post-target activation artifact is present.

The main implementation risk is not RSA verification itself. It is
accidentally turning an undocumented serialization, transport, certificate, or
firstness interpretation into a choice that can be made after the future pulse
is visible.

## 3. Local v2 basis

This design was prepared after complete review of:

- `docs/paper/E1_BLIND_COHORT_AMENDMENT_V2_2026-07-26.md`
- `docs/paper/e1-blind-cohort-amendment-v2.json`
- `src/waferqeq_compiler/e1_blind_cohort_v2.py`
- `tests/test_e1_blind_cohort_amendment_v2.py`

The v2 implementation correctly keeps the authoritative split/case/seed API
absent until an operational index, exact evidence contract, two disjoint
verifier closures, verifier reports, and timestamping requirements are
satisfied. This document preserves that boundary.

The required v2 evidence logical classes are:

- `anchor_pulse_bytes`
- `candidate_pulse_bytes`
- `candidate_predecessor_bytes`
- `candidate_successor_bytes`
- `certificate_bytes`
- `http_metadata`
- `intervening_pulse_bytes`
- `next_response_bytes`
- `previous_response_bytes`
- `target_response_bytes`

The required verifier-agreement fields are exactly:

- `candidate_uri`
- `chain_valid`
- `firstness`
- `output_value`
- `signature_valid`
- `timestamp`

The six fields are necessary, but Section 8 adds separate input and policy
bindings so that two equal-looking answers cannot have been produced from
different bundles or rules.

## 4. Official source set

Only official NIST sources were used for the protocol review:

1. [NIST Randomness Beacon 2.0 project and API page](https://csrc.nist.gov/projects/interoperable-randomness-beacons/beacon-20)
2. [NISTIR 8213 Initial Public Draft publication page](https://csrc.nist.gov/pubs/ir/8213/ipd)
3. [Draft NISTIR 8213 PDF](https://nvlpubs.nist.gov/nistpubs/ir/2019/NIST.IR.8213-draft.pdf)
4. [Official Beacon 2.0 XSD](https://csrc.nist.gov/csrc/media/Projects/interoperable-randomness-beacons/documents/certificate/beacon-2.0.xsd)

The project page identifies Beacon 2.0 as a beta/work in progress. It documents
512-bit, sequence-numbered, timestamped, signed, hash-linked pulses at a
nominal 60-second period; POSIX-millisecond time queries; direct chain/pulse,
time, previous, next, and certificate calls; and HTTP 404 when no pulse exists.

NISTIR 8213 remains an Initial Public Draft published in May 2019. Its
publication page contains a 2025 planning note that NIST continues to develop
it. The official API and XSD must therefore not be assumed to be a byte-for-byte
implementation of every draft rule.

Before implementation freeze, exact bytes of these sources, their response
metadata, and SHA-256/SHA-512 digests must be vendored under `vendor/nist/e1/`.
Neither verifier may download specifications at runtime.

## 5. P0 official-source conflicts

The draft and current XSD are not sufficiently consistent to select a signed
byte representation by inspection alone.

| Issue | Draft NISTIR 8213 | Current official XSD or API page | Required decision |
|---|---|---|---|
| Variable-field length prefixes | `BytLen` is an 8-byte big-endian `uint64` | XSD signature annotations describe 4-byte lengths | Resolve with authentic historical known-answer tests and freeze one exact rule |
| `external.statusCode` | `uint64`, serialized in 8 bytes | Schema type is narrower and signature annotations describe a 4-byte representation | Freeze exact accepted wire type, range, and width |
| Signature contribution to `outputValue` | Signature is length-prefixed before hashing | XSD annotations appear to append raw decoded signature bytes | Freeze the uniquely validating representation |
| `certificateId` preimage | SHA-512 of the raw Base64 PEM-formatted certificate file bytes | XSD annotation describes the X.509 ASN.1 encoding | Freeze PEM-versus-DER rule, including line endings and terminal newline behavior |
| Past-output links | Five fixed ordered values: `previous`, `hour`, `day`, `month`, `year` | Variable list with one or more values and provision for other types/order | Freeze exact cardinality, names, order, and serialization |
| Optional fields | All pulse fields participate, with zero values used when external data is absent | `external` and `precommitmentValue` are optional in the schema | Freeze omission-versus-zero behavior |
| Timestamp syntax | Exactly 24 ASCII characters: `YYYY-MM-DDTHH:MM:SS.mmmZ` | `xs:dateTime` accepts a broader lexical space | Require a frozen strict lexical profile |
| Time-query parameter | Draft interface describes a timestamp string | Deployed API page documents POSIX milliseconds | Bind exact integer conversion; never use floating point or local time |
| Response representation | JSON details are deferred by the draft | Project page links an XML XSD but does not fully define content negotiation | Historical pilot must freeze representation, media type, and request headers |

The draft also contains inconsistent prose dates in its shutdown-gap example.
Historical vector selection must therefore bind chain and pulse indices plus
raw captured bytes, rather than trusting a prose date.

### 5.1 Hard wire-profile gate

No verifier may be declared complete until all of the following are true:

1. historical requests were selected before serializer implementation;
2. a separately reviewed capture wrapper archived the unmodified historical
   responses;
3. both candidate implementations independently reconstructed signature input
   and `outputValue`;
4. one and only one documented byte profile validates authentic NIST
   signatures and output values across multiple eras and edge cases;
5. the chosen profile and rejected alternatives are recorded in
   `e1-beacon-wire-profile-v1.json`; and
6. that profile, corpus, and both reports are bound into the operational freeze.

If more than one interpretation survives, if neither validates, or if different
eras require an unregistered profile change, E1 authority remains disabled.
There is no “best effort” interpretation.

## 6. Threat model

The design addresses:

- post-target selection of serialization, timestamp, status, or certificate
  rules;
- a common parser, serializer, or crypto-backend error affecting both
  verifiers;
- response normalization, decompression, redirect following, or overwrite by
  the capture layer;
- choosing a later pulse after silently omitting or failing to retrieve an
  earlier pulse;
- certificate rollover or ambient trust-store differences;
- NIST API, schema, content-type, or cipher drift;
- inconsistent target, previous, next, direct, predecessor, or successor
  responses;
- a verifier reading case data or invoking seed/cohort/solver code;
- source or dependency mutation after historical tests;
- fake implementation diversity produced by two wrappers around the same
  parser, serializer, or crypto library; and
- operational activation with incomplete evidence or mismatched verifier
  inputs.

The design does not claim to cryptographically prove that NIST never created
and withheld an unpublished pulse. The defensible result is firstness relative
to the archived NIST time/previous/next responses and the verified sequence of
produced pulses.

## 7. System architecture

```text
                    NETWORK-ENABLED ZONE

             fixed, source-closed capture state machine
                              |
                 append-only raw response records
                              |
                              v
                  content-addressed evidence bundle

                    OFFLINE / NETWORK-DENIED ZONE

               +----------------+  +----------------+
               | Python verifier|  |  Go verifier   |
               | parser A       |  | parser B       |
               | serializer A   |  | serializer B   |
               | cryptography   |  | Go stdlib      |
               +-------+--------+  +--------+-------+
                       |                    |
                       +---------+----------+
                                 |
                      thin dual-result arbiter
                                 |
               exact agreement and binding equality
                                 |
                      post-target human review
                                 |
                  append-only activation artifact
                                 |
                    existing authority adapter
```

Only the capture state machine may use the network. The verifiers and arbiter
must run with networking disabled, read-only inputs, bounded resources, and no
access to case data or solver packages.

## 8. Exact proposed file layout

### 8.1 Common immutable policy and source data

```text
vendor/nist/e1/
  NIST.IR.8213-draft.pdf
  beacon-2.0.xsd
  beacon-20-project-page.html
  SOURCE.json

docs/paper/
  E1_DUAL_VERIFIER_IMPLEMENTATION_DESIGN_2026-07-26.md
  e1-beacon-wire-profile-v1.json
  e1-beacon-certificate-policy-v1.json
  e1-beacon-evidence-contract-v1.json
  e1-beacon-vector-corpus-v1.json
  e1-beacon-operational-supplement-v1.json
  e1-operational-freeze-index-v1.json
  schemas/
    e1-beacon-capture-bundle-v1.schema.json
    e1-beacon-fetch-plan-v1.schema.json
    e1-beacon-verifier-result-v1.schema.json
    e1-beacon-activation-v1.schema.json
```

Common policy, schemas, raw vectors, and expected outcomes are data. They are
bound by the top-level operational index and deliberately excluded from both
verifier source closures so the existing no-overlap rule remains meaningful.

### 8.2 Python verifier closure

```text
verifiers/e1_python/
  pyproject.toml
  requirements-linux-py311.lock
  wheelhouse-manifest.json
  src/e1vpy/
    __init__.py
    cli.py
    model.py
    parse_wire.py
    serialize.py
    certificate.py
    signature.py
    chain.py
    firstness.py
    result.py
  tests/
    test_parser.py
    test_serialization.py
    test_certificate.py
    test_chain.py
    test_firstness.py
    test_vectors.py
```

### 8.3 Go verifier closure

```text
verifiers/e1_go/
  go.mod
  go.sum
  TOOLCHAIN.json
  cmd/e1verify/main.go
  internal/
    model/
    parsewire/
    serialize/
    certificate/
    signature/
    chain/
    firstness/
    result/
```

Go unit and fuzz tests live beside the packages they exercise.

### 8.4 Network and arbitration closures

```text
tools/e1_beacon_capture/
  cli.py
  state_machine.py
  transport.py
  manifest.py

tools/e1_beacon_dual_verify/
  cli.py
  closures.py
  runner.py
  agreement.py

src/waferqeq_compiler/
  e1_beacon_authority.py
```

The future authority adapter must fail closed whenever the activation artifact
is absent or invalid. It must not be enabled by changing a source constant
after the freeze; activation is data-driven by a separately validated,
append-only artifact.

### 8.5 Closures, evidence, and reports

```text
docs/paper/
  e1-beacon-verifier-python-closure-v1.json
  e1-beacon-verifier-go-closure-v1.json
  e1-beacon-capture-wrapper-closure-v1.json
  e1-beacon-dual-wrapper-closure-v1.json

evidence/e1/
  vectors/
    historical/
    synthetic/
    mutations/
  reports/
    python-v1.json
    go-v1.json
    differential-v1.json
  runs/
  activation/
    e1-authority-activation-v1.json
```

`e1-authority-activation-v1.json` must be absent before successful post-target
verification.

## 9. Genuine disjointness requirements

The two verifiers are independent only if all of these requirements hold:

1. **Different languages:** Python and Go.
2. **Different parsers:** separately written strict parsers; no shared parser,
   schema-generated code, FFI, subprocess delegation, or common executable.
3. **Different serializers:** separately written field-to-byte algorithms; no
   shared serializer or generated byte fixture used as implementation logic.
4. **Different crypto stacks:** Python `cryptography` and Go standard-library
   `crypto/x509`, `crypto/rsa`, and `crypto/sha512`.
5. **Disjoint source closures:** no shared source path or source digest,
   including copied helpers under different names.
6. **Different ownership:** different named owners implement and seal the first
   reports without seeing the other implementation. A third owner maintains
   capture and arbitration.
7. **No shared runtime:** separate processes and isolated dependency trees.
8. **Same immutable data:** both consume exactly the same evidence bundle and
   policy digests. Shared inputs are required; shared executable logic is
   prohibited.
9. **Independent diagnostics:** implementation-specific errors may differ, but
   acceptance/rejection and the normalized security class must satisfy the
   differential report.
10. **Offline execution:** both fail if they attempt DNS, sockets, subprocess
    network access, or access outside the mounted evidence/policy directories.

If the same person or agent authors both implementations, the paper and
artifacts must describe them as *diverse implementations*, not independent
verification, until separate owners complete a genuine independent review.

## 10. Verifier result and binding contract

Each verifier emits one strict UTF-8 JSON result. The agreement object contains
exactly:

```json
{
  "candidate_uri": "...",
  "chain_valid": true,
  "firstness": true,
  "output_value": "...",
  "signature_valid": true,
  "timestamp": "..."
}
```

The surrounding result envelope must also bind:

- evidence bundle SHA-256;
- E1 evidence contract SHA-256;
- wire profile SHA-256;
- certificate policy SHA-256;
- result schema SHA-256;
- historical/synthetic/mutation corpus SHA-256;
- that verifier's source-closure SHA-256;
- dependency/toolchain manifest SHA-256;
- executable or interpreter environment digest; and
- run transcript SHA-256.

The arbiter performs no cryptography or pulse parsing. It:

1. validates both source closures;
2. launches both verifiers offline with the same read-only inputs;
3. enforces time, memory, process, file-count, and output-size limits;
4. strictly parses each result with duplicate-key rejection;
5. requires exact equality of all six agreement fields;
6. requires all validity booleans to be true;
7. requires equality of every common input/policy binding; and
8. emits a differential result that binds both complete outputs.

Equal six-field results with different bundle or policy bindings are a failure.

## 11. Raw-evidence capture design

### 11.1 Network boundary

The capture implementation is the only network-enabled component. It must not:

- import `waferqeq_compiler` authority, split, case, generator, or solver code;
- read case manifests or chemistry datasets;
- derive or print a seed or root;
- generate a cohort or split;
- run a WSE or reference solver; or
- make a request not produced by its frozen state machine.

### 11.2 Endpoint allowlist

The final capture policy must freeze:

- one exact HTTPS origin;
- exact time, previous, next, direct chain/pulse, and certificate path
  templates;
- exact allowed decimal/hex parameter grammar;
- exact request method and headers;
- exact content negotiation established by historical tests; and
- exact allowed HTTP status set for each state.

The following are prohibited:

- `/last` or any “latest” alias;
- arbitrary user-supplied URLs;
- redirects;
- alternate hosts, ports, userinfo, fragments, or path traversal;
- unregistered query parameters or cache-busting nonces;
- cleartext HTTP; and
- automatic fallback to another beacon or representation.

### 11.3 Append-only record format

Each attempt is created with exclusive creation and may never be overwritten:

```text
requests/000042/
  request.json
  response.headers.bin
  response.body.bin
  transport.json
```

`transport.json` records:

- monotonically increasing request ordinal and logical role;
- exact URI, method, and request headers;
- HTTP status, response header count, declared and observed lengths;
- content type and content encoding;
- capture start/end UTC and monotonic duration;
- effective URL and redirect count;
- remote IP;
- TLS and hostname-verification outcome;
- capture-client, TLS-library, and CA-bundle identities;
- exit status and bounded stderr; and
- SHA-256/SHA-512 of every byte artifact.

The client must disable content compression unless the evidence contract
separately binds exact transfer bytes and decoded entity bytes. It must not
silently normalize headers, text encoding, line endings, or body bytes.
Every 404, error, timeout, and partial attempt is retained.

### 11.4 Bundle manifest

The content-addressed manifest maps every v2 logical evidence class to an
ordered list of capture records. It defines:

- cardinality and allowed duplicates;
- request ordering;
- framing for multiple intervening pulses and certificates;
- exact response-body bytes consumed by verifiers;
- whether a direct re-fetch must be byte-identical or only semantically
  identical;
- manifest canonicalization;
- complete-tree digest; and
- maximum body, header, record, and bundle sizes.

The manifest contains no root, seed, cohort, split, case identifier, or solver
result.

### 11.5 Verifier-directed adaptive fetch

When a response reveals the chain index, pulse index, timestamp, or certificate
identifier needed for a subsequent request:

1. the partial bundle is closed for the current phase;
2. both offline verifiers independently emit a schema-valid next-fetch plan;
3. the arbiter requires exact equality of the two plans;
4. capture validates each URI against the frozen template; and
5. only then may the next phase run.

Capture therefore contains no competing pulse parser. One verifier cannot
steer the request sequence alone.

### 11.6 Anchor

The operational supplement must freeze one deterministic pre-target anchor
rule. The proposed initial rule is:

- anchor query time: `2026-08-09T18:00:00.000Z`;
- anchor query integer: `1786298400000`;
- relation to target: target minus six hours; and
- archive every produced pulse by direct chain/pulse index from the anchor
  through the accepted candidate and its successor.

This proposed value becomes authoritative only if historical load testing,
policy review, and the final operational supplement accept it. A different
value cannot be selected after observing its pulse.

The anchor must be captured, verified, and externally timestamped before the
operational-freeze deadline. If the anchor or complete path is unavailable,
there is no seed.

## 12. Offline verification rules

### 12.1 Strict parsing

Both verifiers independently reject:

- duplicate, unknown, missing, or out-of-profile fields;
- wrong element order or cardinality;
- unsupported namespaces, versions, ciphers, or media types;
- XML DTDs, external entities, entity expansion, multiple documents, or
  trailing data;
- JSON duplicate keys, floats, exponent notation, or out-of-profile number
  encodings;
- integers outside the frozen unsigned width;
- malformed or noncanonical URI, timestamp, hex, or list encodings;
- unexpected BOM, character encoding, normalization, or whitespace;
- excessive depth, elements, strings, fields, or body size; and
- any representation not selected by the frozen wire profile.

Timestamp parsing is integer-only and UTC-only. The pulse timestamp must match
the exact frozen 24-character lexical form and convert to milliseconds without
floating point, locale, or local-time operations.

### 12.2 Signature and output

For the initial supported cipher profile, each verifier independently:

1. reconstructs signed fields in the frozen order and widths;
2. serializes strings, integers, hashes, optional values, and past links exactly
   as fixed by the wire profile;
3. computes SHA-512 of fields 1 through 19;
4. verifies RSA PKCS#1 v1.5 using the precomputed SHA-512 digest, avoiding an
   accidental second hash;
5. incorporates the signature into the `outputValue` preimage using the frozen
   empirical signature rule;
6. recomputes SHA-512 `outputValue`; and
7. compares all cryptographic values as exact bytes before emitting canonical
   lowercase hex.

Unknown cipher suites or profile changes fail closed.

### 12.3 URI, time, and chain

Each verified pulse must satisfy:

- HTTPS URI under the frozen origin;
- URI path exactly derived from its `chainIndex` and `pulseIndex`;
- positive chain and pulse indices;
- direct response identity with the corresponding time-based response;
- constant version, cipher suite, and period within a chain;
- pulse-index increments without omission;
- timestamp increments by the frozen period unless a known gap status explains
  the difference;
- immediate predecessor `outputValue` equals candidate `previous`;
- all required hour/day/month/year or frozen variable past links are correct;
- candidate and predecessor certificate relations are consistent with status;
- `SHA512(candidate.localRandomValue)` equals the predecessor
  `precommitmentValue` when required; and
- `SHA512(successor.localRandomValue)` equals the candidate
  `precommitmentValue` when required.

The proposed first operational candidate policy is exact
`candidate.statusCode == 0`. Any set, reserved, unknown, or locally defined bit
rejects that candidate. This pulse-status policy is distinct from allowed HTTP
statuses such as polling 404.

Chain boundaries, certificate rotation, and gaps must have positive historical
and synthetic coverage before they can be handled. Otherwise the attempt fails
closed rather than inferring a rule at target time.

## 13. Certificate policy

The certificate policy is a separate frozen artifact, not whatever the host
operating system happens to trust.

Each verifier independently must:

1. retrieve certificate bytes only from an archived, allowlisted capture;
2. recompute `certificateId` using the empirically selected PEM-or-DER rule;
3. parse the certificate without network access;
4. verify the pulse signature with the certificate public key;
5. evaluate certificate validity at the pulse timestamp, not capture time;
6. enforce frozen key type, minimum modulus size, exponent, signature
   algorithm, BasicConstraints, KeyUsage, ExtendedKeyUsage, subject, issuer,
   and identity rules;
7. build any chain only from the frozen certificate/intermediate/root bundle;
8. enforce the frozen revocation and Certificate Transparency policy; and
9. reject unregistered certificate rotation or an unrecognized
   `certificateId`.

The simplest strong initial policy is an exact allowlist of acceptable NIST
signing certificate bytes/identifiers and keys, with explicit validity rules.
An unexpected rotation produces no seed.

If a flexible CA-chain policy is chosen instead, the evidence contract must add
and bind all required intermediate, root, CRL, OCSP, or CT artifacts. The
current logical evidence list is not sufficient for an unstated online
revocation check. Verifiers must never use ambient root stores or live OCSP.

## 14. Firstness

Firstness is a property of the archived API transcript plus verified produced
pulses, not of one candidate body in isolation.

The frozen algorithm must:

1. poll only the target-time query for `1786320000000` under a fixed cadence
   and retry policy;
2. preserve every attempt, including 404 responses;
3. stop accepting new attempts at the exact prospectively frozen 86,400-second
   boundary;
4. archive target, previous-target, and next-target responses;
5. require the target response to identify the smallest available pulse time
   greater than or equal to the target under the documented API semantics;
6. require previous-target to identify the greatest available pulse time less
   than the target;
7. require next-target to identify the smallest available pulse time greater
   than the target, accounting explicitly for the exact-target case;
8. fetch the candidate through its direct chain/pulse URI and require identity;
9. walk every direct produced-pulse index from the fixed anchor through the
   candidate, so an earlier produced pulse cannot be silently omitted;
10. archive and validate the immediate predecessor and successor;
11. classify an earlier pulse as policy-invalid only when both verifiers agree
    from complete, immutable evidence; and
12. if an earlier pulse is deterministically invalid, obtain the next strict
    time request only through identical verifier-generated fetch plans.

A transport error, missing certificate, inconsistent re-fetch, parser error,
verifier timeout, service equivocation, or incomplete path is not permission to
skip a pulse. It invalidates the attempt.

The publication claim must be scoped as:

> The selected candidate is the first pulse satisfying the frozen validation
> policy at or after the target, relative to the archived NIST
> time/previous/next responses and the verified produced-pulse chain.

It must not claim cryptographic proof that NIST never withheld an unpublished
pulse.

## 15. Historical, synthetic, and mutation corpus

### 15.1 Corpus independence

Historical URIs and times are selected before serializer code is written.
Authentic NIST signatures and output values provide the external byte-level
oracle.

Synthetic positive vectors are generated by a third, non-verifier tool or
manually constructed and independently checked with an external cryptographic
tool. Neither verifier may import that generator. Each positive vector stores
the expected serialized signature preimage, SHA-512 digest, signature, and
`outputValue`, not only an expected accept boolean.

### 15.2 Historical cases

The predeclared historical set should include:

- chain 1 pulse 220394 and pulse 220395, covering the shutdown gap cited by
  NISTIR; indices, rather than the inconsistent prose date, identify the case;
- chain 1 pulses 1 and 2, covering chain start and legacy
  `Version 2.0` spelling;
- chain 2 pulses 1 and 2, covering chain start and corrected `2.0` spelling;
- fixed past time queries at `2025-01-01T00:00:00.000Z` and
  `2026-07-01T00:00:00.000Z`, covering current-era response behavior without
  using a latest endpoint; and
- a certificate-change case found by a prospectively specified deterministic
  historical scan rule, if such a case is needed by the supported policy.

These are planned future historical captures. Their listing here does not
authorize querying them.

### 15.3 Synthetic positives

Committed test-only keys and certificates cover:

- a normal three-pulse chain;
- candidate timestamp exactly equal to target;
- candidate timestamp just after target;
- first policy-invalid pulse followed by first valid pulse;
- a correctly signalled timestamp gap;
- a chain boundary;
- certificate rotation;
- absent external data represented under the frozen rule;
- successor precommit verification; and
- complete anchor-to-successor firstness.

### 15.4 Negative mutations

At minimum, mutate:

- every signed field independently;
- 4-byte versus 8-byte length prefixes;
- big-endian versus little-endian integers;
- signature prehash versus double hash;
- raw versus length-prefixed signature contribution;
- RSA signature length, truncation, and leading-zero handling;
- PEM LF/CRLF, terminal newline, envelope text, and DER-versus-PEM
  `certificateId`;
- past-link type, order, count, duplication, and omission;
- omitted versus zero optional fields;
- integer negative, overflow, leading-zero, float, and exponent forms;
- timestamp case, timezone, precision, leap-second, and whitespace variants;
- URI host case, ports, userinfo, Unicode, percent encoding, query, and
  fragments;
- hex length, case, whitespace, odd length, and leading zeros;
- status and reserved bits;
- predecessor, successor, skip-link, and precommit values;
- certificate validity, trust, key usage, identity, and wrong key;
- target/previous/next contradictions;
- missing or reordered intervening pulses; and
- bundle, profile, closure, dependency, and report binding mismatches.

### 15.5 Differential pass gate

Before operational freeze:

- both verifiers accept every positive vector;
- both produce identical six-field results and common bindings;
- both reject every negative vector;
- both pass parser and resource-exhaustion fuzzing;
- both pass an offline, clean-machine replay;
- both reports bind the exact vector corpus and their own closures/toolchains;
  and
- the differential report binds both complete reports.

Implementation-specific diagnostics may differ, but normalized security classes
and accept/reject outcomes must agree.

## 16. Dependency and toolchain locks

### 16.1 Python

`cryptography` is intentionally absent from the current WaferQEq runtime. It
must not be added as a core compiler dependency.

The Python verifier uses an isolated environment with:

- exact Python implementation, version, ABI, and platform;
- exact `cryptography` version;
- hash-locked wheels for every dependency;
- vendored offline wheelhouse and manifest;
- embedded OpenSSL version and build identity;
- SBOM and license inventory; and
- clean offline installation and replay evidence.

The source closure binds the lockfile and wheelhouse manifest. The operational
index binds actual wheel digests and the environment report.

### 16.2 Go

The Go verifier uses only the standard library:

- exact official Go toolchain version and archive SHA-256;
- `GOTOOLCHAIN=local`;
- `CGO_ENABLED=0`;
- reproducible build flags including `-trimpath`;
- no downloaded modules;
- empty or mechanically justified `go.sum`; and
- source, toolchain, and binary digests.

### 16.3 Capture and arbiter

The capture client and arbiter also require:

- exact interpreter or executable versions;
- exact TLS implementation and CA-bundle bytes;
- lockfiles or binary digests;
- source closures;
- resource-limit configuration;
- network-boundary tests; and
- offline replay of already captured evidence.

No component may auto-update a schema, CA bundle, compiler, package, or
dependency after freeze.

## 17. Required prospective v2.1 operational supplement

The present v2 contract intentionally leaves authority disabled, but it cannot
yet bind all implementation mechanics needed above. A prospective supplement
and validator extension must close these gaps before target observation:

1. bind the wire profile and exact official-source closure;
2. bind certificate, root, rollover, revocation, and CT policy;
3. bind capture-bundle, fetch-plan, verifier-result, and activation schemas;
4. bind capture-wrapper and dual-arbiter source closures;
5. bind historical/synthetic/mutation corpus and all three reports;
6. bind Python dependencies, Go toolchain, capture client, CA bundle, and
   executable/environment digests;
7. make both results bind the same evidence and policy inputs;
8. structurally validate report contents rather than accepting opaque report
   digests;
9. define cardinality and framing for polls, intervening pulses, multiple
   certificates, and any PKI status artifacts;
10. replace the ambiguous accepted “status mask” wording with an exact
    candidate status predicate and unknown-bit behavior;
11. add explicit predecessor/candidate/successor precommit checks;
12. freeze ISO timestamp-to-POSIX-millisecond conversion and exact request
    representation;
13. freeze polling, retry, caching, clock, and 86,400-second boundary behavior;
14. freeze the anchor rule and chain-boundary behavior;
15. bind external timestamp tokens and their validation policy; and
16. define the activation artifact and immutable failure state.

The supplement may fill previously open mechanics. It may not change the
target, availability horizon, cohort logic, or candidate-selection rule after
future output is visible.

## 18. Freeze and activation schedule

### 2026-07-26 through 2026-07-27

- draft and review the v2.1 operational supplement;
- vendor and hash official static source documents;
- define wire, certificate, evidence-bundle, result, fetch-plan, and activation
  schemas;
- predeclare historical queries; and
- review a network-disabled capture design.

This phase does not itself authorize a query.

### 2026-07-28 through 2026-08-01

- two owners independently implement Python and Go verifiers;
- a third owner implements capture and arbitration;
- add no-authority and isolation tests; and
- preserve source-closure separation.

### 2026-08-02 through 2026-08-04

- after separate authorization, run fixed historical known-answer capture;
- uniquely resolve and freeze the deployed wire profile;
- construct and independently check synthetic vectors;
- run the mutation/differential campaign; and
- seal initial verifier reports.

### 2026-08-05 through 2026-08-07

- run fuzzing and adversarial tests;
- perform clean Linux offline installs and replays;
- verify network denial and resource limits;
- review certificate and firstness policies; and
- resolve every P0 and P1 finding.

### 2026-08-08

- seal source, policy, schemas, official-source closure, corpus, dependencies,
  toolchains, reports, and wrapper artifacts;
- generate an operational-index template whose only permitted later fill is
  the predeclared anchor evidence digest;
- signed-tag or commit the sealed tree; and
- obtain an external timestamp.

### 2026-08-09

- under separate authorization, capture the prospectively fixed anchor;
- verify it with both offline verifiers;
- fill only the allowed anchor slot;
- validate the complete final operational index;
- verify that no other digest changed; and
- externally timestamp the final index before `2026-08-09T23:59:59Z`.

### 2026-08-10 and after

- only a separately authorized run may begin target capture;
- run both verifiers offline against the closed evidence bundle;
- require exact result and binding agreement;
- conduct independent human evidence review;
- create the activation artifact only on complete success; and
- allow existing deterministic authority code to consume `output_value` only
  after activation validation.

There is no source edit or policy amendment after target observation.

## 19. Kill gates

Any one of the following permanently blocks authority for this E1 attempt
unless a prospectively permitted pre-target repair is completed and re-frozen:

1. official wire serialization remains ambiguous;
2. historical authentic signatures or `outputValue` do not validate uniquely;
3. API representation, version, cipher, field set, or schema drifts from the
   frozen profile;
4. certificate identity, validity, trust path, rollover, or revocation status is
   outside the frozen policy;
5. the target, previous, next, direct, predecessor, successor, anchor, or
   intervening evidence is missing, inconsistent, or oversized;
6. the complete anchor-to-successor path cannot be verified;
7. a pulse would be skipped because of transport, parser, certificate,
   availability, or verifier failure rather than deterministic policy;
8. either verifier crashes, times out, exceeds resources, or attempts network
   access;
9. the verifiers disagree on any agreement field, validity decision, next-fetch
   plan, or common binding;
10. source closures overlap, mutate, or cannot be reproduced;
11. dependency, toolchain, executable, schema, policy, report, or corpus digest
    differs from the freeze;
12. external timestamping is absent or later than the deadline;
13. the 86,400-second availability boundary is reached without a complete valid
    candidate;
14. the activation artifact is absent, malformed, overwritten, or does not bind
    the exact freeze index and verifier outputs;
15. any component accessed case/cohort data before activation;
16. any root, seed, split, cohort, or solver output was produced before the
    authority gate; or
17. any post-observation manual exception, fallback, reinterpretation, or policy
    amendment is proposed.

The response to a kill gate is **no seed, no cohort, and no solver run**. It is
not a fallback beacon, latest pulse, manual candidate, or undocumented repair.

## 20. Red-team checklist

### Parsing and canonicalization

- duplicate, missing, unknown, and reordered fields;
- XML namespaces, DTD/entity attacks, encoding/BOM, trailing documents, depth
  and size;
- JSON duplicate keys and number grammar;
- every integer width and endian variant;
- URI Unicode, percent encoding, path, host, port, query, and fragment cases;
- timestamp lexical and integer-conversion cases;
- hex and signature length/case/leading-zero cases; and
- every documented draft/XSD conflict.

### Cryptography and certificate

- prehash versus double-hash;
- wrong certificate, key, signature, padding, and cipher;
- PEM/DER and line-ending `certificateId` cases;
- pulse-time expiry and not-yet-valid cases;
- BasicConstraints, KeyUsage, EKU, identity, trust-anchor, and rollover cases;
- ambient trust-store access; and
- unknown or missing PKI status artifacts.

### Chain and firstness

- predecessor/successor/output/precommit mismatch;
- pulse-index omission or duplication;
- timestamp gaps with correct and incorrect status;
- certificate change and chain boundary;
- past-link corruption;
- exact-target and just-after-target;
- invalid-first-then-valid;
- contradictory target/previous/next;
- stale cached 404 and conflicting re-fetch;
- cutoff boundary and clock rollback; and
- incomplete anchor path.

### Capture and arbitration

- redirects and origin/path escape;
- latest-endpoint escape;
- compression and normalization;
- header/body/record/bundle exhaustion;
- partial response and 200 error envelope;
- append-only overwrite and TOCTOU;
- verifier-generated fetch-plan disagreement;
- one verifier using different inputs;
- closure-path aliases and copied-source digest overlap;
- malformed, duplicate, extra, or oversized result fields; and
- offline network or filesystem escape attempts.

### No-authority boundary

- static import/AST scans for case, seed, split, generator, and solver symbols;
- verifier and capture mounts contain no case data;
- outputs contain no root, seed, cohort, split, case ID, or solver result;
- absent activation artifact always raises;
- invalid activation artifact always raises; and
- no implementation test creates an authoritative cohort as a side effect.

## 21. Completion criteria

The implementation phase is complete only when:

- the v2.1 supplement and validators are frozen;
- the wire profile is uniquely supported by authentic historical known-answer
  tests;
- two genuinely disjoint verifier closures exist;
- capture and arbiter closures exist;
- all positive, negative, fuzz, isolation, and differential gates pass;
- certificate and firstness policies are complete;
- every dependency and toolchain is reproducibly locked;
- the operational index validates and is externally timestamped before the
  deadline;
- authority remains disabled before target; and
- a clean third-party replay can reproduce historical reports without network
  access.

These criteria prepare E1 for a later authorized observation. They do not
themselves authorize that observation.

## 22. Final non-authorization statement

Checking in this document authorizes only further review and planning.

It explicitly authorizes **no Beacon endpoint query, no evidence capture, no
seed or root derivation, no cohort or split generation, and no chemistry/WSE
solver execution**. Those actions remain prohibited until their separate
prospective gates and authorizations are satisfied.
