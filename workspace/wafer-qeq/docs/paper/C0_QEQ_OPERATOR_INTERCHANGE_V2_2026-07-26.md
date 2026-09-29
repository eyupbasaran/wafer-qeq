# C0 QEq operator interchange v2

Date: 2026-07-26  
Status: development candidate; unactivated; evidence-ineligible

## 1. Purpose and authority

This document is the normative contract for a source-bound, sparse,
explicit-periodic-image QEq operator frame. Its purpose is to give the
chemistry acquisition lane, an independent replay verifier, and the
communication-demand compiler one unambiguous frame representation.

The words **MUST**, **MUST NOT**, **SHOULD**, and **MAY** are normative. A
frame conforms only when its manifest, payload, and every invariant below
pass. JSON Schema validation alone is necessary but insufficient.

This version is deliberately a representation candidate:

- it is restricted to a serial, all-atom, neutral `qeq/reaxff` group;
- it does not prove that a producer reconstructed the raw source correctly;
- it does not validate a force field, chemistry, forces, or dynamics;
- it does not authorize chemistry acquisition, protected-cohort access,
  simulator execution, device execution, or a performance claim; and
- it does not import or confer authority on the GPL-separated exporter or the
  unresolved `reaxff_qeq.py` reconstruction.

The normative JSON Schema is
`docs/paper/schemas/qeq-operator-frame-v2.schema.json`.

## 2. Two-file envelope and canonical manifest

A frame envelope is a directory containing exactly two regular files:

```text
manifest.json
payload.bin
```

Neither file may be a symbolic link, and `payload.path` is exactly
`payload.bin`. A consumer MUST resolve both paths beneath the envelope
directory and reject path escape, replacement during validation, missing
files, and extra payload bytes.

`manifest.json` is canonical ASCII JSON:

1. decode as UTF-8 and require every decoded code point to be ASCII;
2. reject duplicate keys during parsing, before constructing an object;
3. reject every JSON floating-point token, including exponent notation;
4. permit JSON integer tokens only for integer-valued fields admitted by the
   Schema: versions, frame index and source timestep, source rank count,
   atom/operator/logical-pair counts, solver limits and counts, payload byte
   count, and descriptor shape dimensions, offsets, and byte sizes;
5. represent every binary64 physical value as exactly 16 lowercase
   hexadecimal characters containing its big-endian IEEE-754 binary64 bits;
6. reject unknown fields recursively using the closed Schema;
7. serialize with keys sorted lexicographically, separators `,` and `:`, no
   insignificant whitespace, ASCII escaping enabled, and no terminal newline;
   and
8. require the input bytes to equal that serialization byte for byte.

The frame-manifest SHA-256 is the SHA-256 of those canonical bytes. It is
carried by an external receipt and, after the first frame, by
`identity.previous_frame_manifest_sha256`. It is not inserted into the
manifest itself; doing so would create a self-hash cycle. The first frame in a
group uses the empty string. A nonempty previous-frame digest is a backward
link only and grants no permission to inspect a later frame.

The exact top-level keys are:

```text
schema, version, status, evidence_eligible, identity, source, units, counts,
cell, operator, dual_rhs, source_solver, payload, claim_boundary
```

All nested keys and fixed strings are closed by the Schema. In particular:

- `schema = "waferqeq.qeq-operator-frame"`;
- `version = 2`;
- `status = "development-candidate-unactivated"`;
- `evidence_eligible = false`;
- `identity.case_partition = "unassigned-development"`;
- source engine, format, QEq style, group, rank count, units, representations,
  sign rules, and claim-boundary fields have the exact fixed values in the
  Schema; and
- all SHA-256 and SHA-1 strings are lowercase hexadecimal of length 64 and 40,
  respectively.

The four source SHA-256 bindings are `raw_frame_sha256`,
`producer_source_closure_sha256`, `upstream_input_manifest_sha256`, and
`acquisition_protocol_sha256`. They identify the raw frame or fixture,
producer source closure, upstream input manifest, and acquisition protocol.
Every one is a nonzero, actual content identity; an all-zero placeholder is
forbidden. They are bindings, not attestations that those sources were
reviewed.

Source provenance is a closed conditional variant:

| Image authority | Engine / commit field | Source format / version | QEq style | Meaning |
| --- | --- | --- | --- | --- |
| `synthetic-explicit-integer-v2` | `SYNTHETIC`; `engine_commit_sha1` is the exact 40-zero sentinel and explicitly is not a commit | `WAFERQEQ_SYNTHETIC_QEQ_SYSTEM`; 2 | `synthetic-qeq/reaxff-contract` | Test-only explicit-image fixture. The four SHA-256 fields bind canonical fixture bytes, fixture-generator closure, fixture-input manifest, and synthetic protocol. It makes no LAMMPS provenance claim. |
| `exporter-explicit-integer-v2` | `LAMMPS`; nonzero pinned commit | `WAFERQEQ_QEQ_SYSTEM`; 2 | `qeq/reaxff` | An exporter emitted the integer image identity directly. Independent raw-source replay is still required. |
| `displacement-derived-v1-diagnostic` | `LAMMPS`; nonzero pinned commit | `WAFERQEQ_QEQ_SYSTEM`; 1 | `qeq/reaxff` | A v1 displacement made a diagnostic envelope. It is not a source-exact representation candidate and is never source-exact evidence. |

All variants retain `qeq_group = "all-atoms"` and `mpi_ranks = 1`. Any other
engine/authority/format/version/style combination fails closed.

The manifest also obeys these cross-field rules. The Schema expresses the
closed provenance and claim variants, while implementations independently
enforce all of them:

- `identity.previous_frame_manifest_sha256` is empty if and only if
  `identity.frame_index == 0`; every later frame has a nonempty SHA-256;
- `displacement-derived-v1-diagnostic` is used if and only if
  `source.source_format_version == 1`, while either explicit-integer-v2
  authority requires `source.source_format_version == 2`;
- `claim_boundary.source_exact_representation_candidate` is true if and only
  if the image authority is one of the two explicit-integer-v2 variants; it is
  false for `displacement-derived-v1-diagnostic`;
- unknown future source-format versions fail closed until a compatibility rule
  is registered;
- `source_solver.tolerance_f64be` decodes to a finite value `tolerance` with
  `0 < tolerance <= binary64(1e-8)`; and
- both source matvec counts are positive and strictly less than
  `source_solver.max_iterations`.

## 3. Binary payload

All multibyte integers are big-endian two's-complement or unsigned integers
as named. `f64be` is big-endian IEEE-754 binary64. Payload arrays are tightly
packed with no alignment padding.

The 32-byte header is:

| Byte offset | Bytes | Field |
| ---: | ---: | --- |
| 0 | 8 | magic bytes `57 51 45 51 4f 50 32 00` (`WQEQOP2\0`) |
| 8 | 4 | unsigned version, exactly 2 |
| 12 | 4 | unsigned reserved word, exactly 0 |
| 16 | 8 | unsigned atom count `N` |
| 24 | 8 | unsigned operator-entry count `M` |

`N` and `M` MUST equal `counts.atoms` and `counts.operator_entries`. The
blocks after the header occur in this exact order:

| Index | Name | Dtype | Shape | Offset | Bytes |
| ---: | --- | --- | --- | ---: | ---: |
| 0 | `cell_origin` | `f64be` | `[3]` | 32 | 24 |
| 1 | `cell_matrix` | `f64be` | `[3,3]` | 56 | 72 |
| 2 | `periodic` | `u8` | `[3]` | 128 | 3 |
| 3 | `atom_id` | `u64be` | `[N]` | 131 | `8N` |
| 4 | `atom_type` | `u32be` | `[N]` | `131+8N` | `4N` |
| 5 | `atomic_number` | `u16be` | `[N]` | `131+12N` | `2N` |
| 6 | `position_wrapped` | `f64be` | `[N,3]` | `131+14N` | `24N` |
| 7 | `chi` | `f64be` | `[N]` | `131+38N` | `8N` |
| 8 | `eta` | `f64be` | `[N]` | `131+46N` | `8N` |
| 9 | `gamma` | `f64be` | `[N]` | `131+54N` | `8N` |
| 10 | `source_b_s` | `f64be` | `[N]` | `131+62N` | `8N` |
| 11 | `source_b_t_raw` | `f64be` | `[N]` | `131+70N` | `8N` |
| 12 | `source_s_start` | `f64be` | `[N]` | `131+78N` | `8N` |
| 13 | `source_t_start_raw` | `f64be` | `[N]` | `131+86N` | `8N` |
| 14 | `source_s_final` | `f64be` | `[N]` | `131+94N` | `8N` |
| 15 | `source_t_final_raw` | `f64be` | `[N]` | `131+102N` | `8N` |
| 16 | `source_charge` | `f64be` | `[N]` | `131+110N` | `8N` |
| 17 | `edge_lo_id` | `u64be` | `[M]` | `131+118N` | `8M` |
| 18 | `edge_hi_id` | `u64be` | `[M]` | `131+118N+8M` | `8M` |
| 19 | `edge_image` | `i32be` | `[M,3]` | `131+118N+16M` | `12M` |
| 20 | `edge_displacement_source` | `f64be` | `[M,3]` | `131+118N+28M` | `24M` |
| 21 | `edge_weight` | `f64be` | `[M]` | `131+118N+52M` | `8M` |

Therefore:

```text
payload.bytes = 131 + 118*N + 60*M
```

The 22 `payload.arrays` descriptors MUST reproduce the table exactly. Each
descriptor SHA-256 covers exactly its block bytes, including the empty byte
string for a zero-length edge block. `payload.sha256` covers the complete
payload, header included. Offsets and sizes are checked with overflow-safe
integer arithmetic before slicing. There is no implicit padding and no
unhashed region.

All binary64 payload values and manifest bit strings MUST decode to finite
values. Signed zero is retained as source data where it occurs; NaN and
infinity are rejected. `atom_id` values are positive, strictly increasing,
and unique. `atom_type` values are positive. `atomic_number` values are in
`1..118`. `periodic` contains only 0 or 1. `eta` and `gamma` are strictly
positive. Positions, displacements, and all source vectors are finite. Every
`edge_weight` is strictly positive; positive zero, negative zero, and negative
weights are rejected so retaining or omitting a zero-weight edge cannot create
two operator encodings or a false logical demand.

All atoms sharing one `atom_type` MUST have identical `atomic_number`, `chi`,
`eta`, and `gamma` payload bit patterns. Different atom types MAY map to the
same atomic number. This prevents one source type from silently denoting
multiple QEq parameter records without incorrectly requiring a one-to-one
type-to-element mapping.

## 4. Cell, cutoff, and explicit periodic images

`cell_matrix` uses row vectors in the exported restricted-triclinic Cartesian
frame:

```text
A = [ a ] = [ xprd   0      0   ]
    [ b ]   [ xy     yprd   0   ]
    [ c ]   [ xz     yz     zprd]
```

The structural zeros are positive binary64 zero. `xprd`, `yprd`, and `zprd`
are positive. `cell_origin` is the restricted-frame box origin, and
`position_wrapped` contains wrapped Cartesian coordinates in this same frame.
The determinant MUST be positive.

Every finite binary64 input is first interpreted as its exact dyadic rational.
Cell-volume, cutoff, distance, displacement, and face-height decisions below
are then made with exact integer/rational arithmetic. A binary64
approximation to either side of a gate is forbidden.

Wrapped positions are canonicalized with the oriented reciprocal numerators:

```text
r  = position_wrapped
p  = r - cell_origin
g_0 = b cross c
g_1 = c cross a
g_2 = a cross b
V   = det(A) > 0
```

For every atom and every axis `k`, periodic or nonperiodic, require the exact
dyadic-rational primary-cell gate:

```text
0 <= p dot g_k < V
```

The lower face is included and the upper face is excluded. Periodicity controls
only whether a nonzero edge-image component is legal; every exported atom must
still lie inside the primary cell on a nonperiodic axis. This containment also
prevents an unconstrained coordinate magnitude from loosening the displacement
reconstruction gate below.

Let `c_lo` and `c_hi` be the exact values represented by
`operator.cutoff_lower_f64be` and `operator.cutoff_upper_f64be`. Require:

```text
0 <= c_lo < c_hi
```

If `c_lo` is numerically zero, its manifest bits MUST be positive binary64
zero, `0000000000000000`; negative zero is an alternate encoding and fails.

For periodic axis `k`, use the oriented `g_k` above and let:

```text
V   = det(A)
h_k = V / ||g_k||
```

Because `V > 0`, the strict face-height gate is evaluated without a square
root:

```text
V^2 > c_hi^2 * (g_k dot g_k)
```

This MUST hold for every axis whose `periodic[k]` is 1. Equality fails. The
rule is face height greater than `c_hi`, not greater than `2*c_hi`, and raw
cell-row lengths are not a substitute in a tilted cell.

For edge `e`, define:

```text
i = edge_lo_id[e]
j = edge_hi_id[e]
n = edge_image[e]                    # signed integer row-basis coefficients
p_i = r_i - cell_origin
p_j = r_j - cell_origin
d_exact = p_j - p_i + n @ A
d_source = edge_displacement_source[e]
```

Thus `n[k]` multiplies cell row `A[k]`. If an upstream record arrives with
the endpoints reversed, canonicalization swaps the endpoints and negates
both `n` and `d_source`. An image component MUST be zero on a nonperiodic
axis.

Binary64 coordinate-generation order can introduce a small rounding
difference even when the integer image is authoritative. For component `c`,
form entirely with exact rationals:

```text
L_c = max(1,
          |p_j[c]| + |p_i[c]| + sum_k |n[k] * A[k,c]|)
allowed_c = 32 * 2^-53 * L_c

allowed_c <= binary64(1e-10 angstrom)
|d_source[c] - d_exact[c]| <= allowed_c
```

The exact binary64 resolution cap is `1e-10` angstrom with bits
`3ddb7cdfd9d7bdbb`. Both comparisons are inclusive and exact-rational. The cap
rejects a cell whose stored coordinates are too poorly resolved to reconstruct
an in-cutoff displacement, even if its positions pass primary-cell containment.
Using cell-relative coordinates also makes the gate invariant to a common
translation of the origin and positions; a large absolute origin MUST NOT
loosen it. These rules are fixed by
`operator.edge_displacement_check =
"componentwise-exact-rational-32u-cell-relative-l1-capped-v3"`.
Independently require the inclusive upper-cutoff test:

```text
d_source dot d_source <= c_hi^2
```

also in exact rational arithmetic.

Each operator entry has `edge_lo_id < edge_hi_id`; self-image and zero-image
self records are both rejected. Entries are ordered strictly by:

```text
(edge_lo_id, edge_hi_id, image[0], image[1], image[2])
```

The key is unique. Two records with the same endpoints and different image
vectors are distinct physical operator contributions and MUST remain distinct.
They are never deduplicated, overwritten, or prematurely summed. Two records
with the same complete key are noncanonical and are rejected.

Interchange semantic identity includes the full source bit record: canonical
endpoint/image identity, position/origin bits, displacement bits, and weight
bits. Signed-zero or nearby displacement bit patterns retained under the 32u
gate are distinct source observations, not alternate encodings of one record.
Canonical uniqueness applies to endpoint/image reversal and duplicate complete
keys; it is not a claim that every mathematically equivalent real geometry has
one binary representation.

## 5. Operator semantics

The payload denotes the real symmetric linear operator:

```text
(H x)[i] = eta[i] * x[i]
```

with, for every edge `(i,j,n,w)`, one additional contribution
`w*x[j]` to row `i` and `w*x[i]` to row `j`. Every distinct image record is
applied. `eta` is the effective source diagonal; no extra factor of two is
applied. Version 2 has no self-edge accumulation rule because self edges are
illegal.

The operator is a mathematical real-linear object whose stored scalar values
are bit-exact. This format does not claim a bit-exact floating-point SpMV
evaluation order. A verifier MUST nevertheless:

- assemble an independent bounded-fixture dense operator without calling the
  producer's sparse-action helper;
- compare independent dense and sparse actions under the prospectively frozen
  numerical rule;
- retain and test all duplicate-endpoint, distinct-image contributions; and
- reject mutation, omitted entries, alternate ordering, and count or hash
  disagreement.

## 6. Source and WaferQEq signs

The objective and neutral constraint are:

```text
E(q) = chi^T q + 0.5 q^T H q
1^T q = Q
Q = +0.0
```

With `L = E + lambda*(1^T q - Q)`, stationarity is
`Hq + chi + lambda*1 = 0`. The source and normalized systems are:

```text
H s             = -chi
H t_raw         = -1
t_wafer         = -t_raw
H t_wafer       = +1
source_u        = (sum(s) - Q) / sum(t_raw)
wafer_lambda    = -source_u
q               = s - source_u*t_raw
                = s - wafer_lambda*t_wafer
```

The following are exact bit rules, not naming hints:

- `source_b_s` is `chi` with its binary64 sign bit XORed;
- every `source_b_t_raw` element is binary64 `-1`;
- WaferQEq `t` starts and finals are derived from their raw source vectors by
  XORing the binary64 sign bit;
- the WaferQEq second RHS is binary64 `+1`;
- `wafer_lambda` is `source_u` with its binary64 sign bit XORed; and
- physical atom charge is `source_charge` without a sign change.

`dual_rhs.total_charge_f64be` is exactly positive zero,
`0000000000000000`. Nonzero-charge frames are outside v2. The recorded
`source_u_f64be`, source charge reconstruction, both residuals, neutrality,
stationarity, and bounded-fixture direct FP64 solution agreement are mandatory
self-consistency checks under the reference rules in Section 7. A zero or
numerically unsafe `sum(t_raw)` fails the frame.

`source_solver.matvecs_s` and `matvecs_t` include the initial residual
matrix-vector product. Solution updates equal `matvecs - 1`, and source
residual convergence is recorded only when `matvecs < max_iterations` for each
RHS. If either matvec count is 1, its start and final vectors MUST be bitwise
identical because zero solution updates occurred.

For counts greater than 1, endpoint self-consistency does not authenticate the
reported iteration count or history. Those remain unverified source metadata
until a separate raw-source/transcript or sequence receipt binds them. An
envelope self-consistency receipt MUST set source matvec-count and history
reconstruction claims to false.

## 7. Reference FP64 replay and bounded-fixture qualification

### 7.1 Arithmetic environment and order

All v2 verifier metrics use IEEE-754 binary64, round-to-nearest,
ties-to-even. Every multiply, add, subtract, and divide is rounded separately.
Square root is correctly rounded to binary64 under the same rounding mode.
Fused multiply-add, extended-precision accumulation, reassociation, pairwise
or compensated summation, and contraction are forbidden in the reference
replay. Constants written in decimal below are first converted to their
nearest binary64 values.

Any nonfinite reference-arithmetic intermediate, including overflow or an
invalid operation, is a hard failure. Saturation, NaN-tolerant comparisons,
and allowing an unordered NaN comparison to pass are forbidden.

Atoms are visited in strictly increasing `atom_id` order. Edges are visited in
the one global canonical payload order
`(edge_lo_id, edge_hi_id, image[0], image[1], image[2])`. A `leftfold`
starts from positive binary64 zero and visits its operands in that canonical
order, rounding each addition before the next operand.

For a binary64 input vector `x`, reference `H x` is evaluated as follows:

1. in atom order, initialize `y[i] = RN(eta[i] * x[i])`;
2. for each edge `(i,j,n,w)` in global canonical edge order, compute and round
   `w*x[j]`, add and round it into `y[i]`, then compute and round `w*x[i]` and
   add and round it into `y[j]`; and
3. do not aggregate distinct images before these operations.

`RN` denotes one binary64 rounding under the environment above. This order
defines verifier replay and the metrics in this section. It does **not** bind
the accumulation order of a WSE SpMV kernel. A WSE implementation may use a
different parallel order, but its result must pass the separately frozen
numerical acceptance gates.

### 7.2 Source scalar, denominator safety, and dual residuals

In atom order, form:

```text
S = leftfold(source_s_final)
T = leftfold(source_t_final_raw)
A = leftfold(abs(source_t_final_raw))
```

The denominator is unsafe and the frame fails when:

```text
T >= -2^-52 * max(1, A)
```

The multiplication in that comparison is separately rounded. Otherwise:

```text
source_u_ref = RN(RN(S - Q) / T)
```

where `Q` is positive binary64 zero. The bits of `source_u_ref` MUST equal
`dual_rhs.source_u_f64be` exactly.

At least one `chi` element MUST be numerically nonzero. An all-zero
electronegativity vector fails v2 rather than producing `0/0` in the scaled
first-RHS residual.

For each pair `(b,x)` equal to
`(source_b_s,source_s_final)` and
`(source_b_t_raw,source_t_final_raw)`, compute `y = Hx` using Section 7.1,
then:

```text
r[i]           = RN(b[i] - y[i])
num            = leftfold(RN(RN(r[i] * r[i]) / eta[i]))
den            = leftfold(RN(b[i] * b[i]))
rho            = RN(sqrt(num) / sqrt(den))
residual_limit = max(RN(binary64(1.05) * tolerance), binary64(5e-14))
```

The square and division for each `num` term are separate operations.
`den <= 0`, a nonfinite intermediate, or either residual
`rho > residual_limit` fails. Acceptance is inclusive: both residuals MUST
satisfy `rho <= residual_limit`.

### 7.3 Charge, neutrality, and KKT backward error

For every atom, charge reconstruction uses a separately rounded product and
subtraction:

```text
q_reconstructed[i] =
    RN(source_s_final[i] -
       RN(source_u_ref * source_t_final_raw[i]))
```

Let:

```text
q_scale = max(1, max_i abs(source_charge[i]))
q_error = max_i abs(RN(q_reconstructed[i] - source_charge[i]))
```

Require:

```text
q_error <= RN(binary64(5e-12) * q_scale)
```

For neutrality, compute `Q_ref = leftfold(source_charge)` and
`Q_l1 = leftfold(abs(source_charge))`, both in atom order. Require:

```text
abs(Q_ref) <= RN(binary64(5e-12) * max(1, Q_l1))
```

Construct:

```text
K = [ H    1 ]
    [ 1^T  0 ]

z = [ source_charge, wafer_lambda ]
c = [ -chi, Q ]
r_K = K z - c
```

where `wafer_lambda` is the sign-bit XOR of `source_u_ref`. Assemble `H`
symmetrically in canonical edge order and evaluate every product, sum, and
subtraction using this section's reference rules. Matrix infinity norms use
row sums formed by a positive-zero left fold over columns in canonical atom
order. Vector infinity norms are maxima of absolute binary64 values. Define
the normwise KKT backward error:

```text
beta_den = RN(RN(||K||_inf * ||z||_inf) + ||c||_inf)
beta     = RN(||r_K||_inf / beta_den)
kkt_limit = max(RN(binary64(8) * residual_limit), binary64(5e-12))
```

A zero or nonfinite `beta_den` fails. The frame passes this check only when
`beta <= kkt_limit`, inclusively.

### 7.4 Bounded synthetic qualification and certificates

The C0 bounded-fixture size cap is exactly 256 atoms. For a fixture with
`N <= 256`, an independent implementation MUST:

1. assemble the binary64 replay matrix `H_replay` symmetrically, starting
   every off-diagonal entry at positive zero and accumulating weights in
   global canonical edge order;
2. independently assemble `H_interval`, an outward interval enclosure of the
   exact-real operator denoted by all distinct-image records;
3. compare sparse and replay-dense action bitwise on every standard-basis
   vector;
4. execute the frozen scalar Cholesky and augmented KKT replay algorithms on
   `H_replay`;
5. separately prove SPD of the exact-real operator with the frozen
   outward-interval `LDL^T` certificate on `H_interval`;
6. separately certify the Gaussian right-inverse candidate against the
   interval KKT operator with a Neumann residual bound; and
7. use outward interval-operator residual and forward-error bounds for the
   final charge check.

A replay result is not a numerical certificate. In particular, scalar
Cholesky success alone MUST NOT set `spd_certified = true`, and the Gaussian
right-hand-side block MUST NOT be called `K^-1` until the right-inverse
certificate below passes.

#### 7.4.1 Deterministic scalar replay

The Cholesky replay identifier is
`scalar-rne-cholesky-unpivoted-canonical-v1`. Initialize every unfilled entry
of `L` to positive zero. For `i = 0..N-1` and `j = 0..i`, initialize
`acc = +0` and, for `k = 0..j-1`, evaluate
`acc = RN(acc + RN(L[i,k] * L[j,k]))`. Then evaluate
`delta = RN(H_replay[i,j] - acc)`. When `i == j`, require finite `delta > 0` and set
`L[i,j] = RN(sqrt(delta))`; otherwise set
`L[i,j] = RN(delta / L[j,j])`. A zero divisor or nonfinite intermediate
fails. This closure-bound scalar replay is a deterministic cross-check, not
the SPD proof.

The solve/right-inverse-candidate replay identifier is
`scalar-rne-gaussian-partial-pivot-low-row-tie-augmented-v1`. Form the single
augmented array `[K | c | I]`. At elimination column `k`, select the row with
maximum `abs(a[row,k])` over rows `k..N`; an exact magnitude tie selects the
lowest row index. Swap the complete augmented rows. For each row `i = k+1..N`,
evaluate `m = RN(a[i,k] / a[k,k])`, write the eliminated slot directly as
canonical positive zero, and update first the remaining matrix columns and
then the augmented right-hand-side columns, all in ascending column order:

```text
a[i,j] = RN(a[i,j] - RN(m * a[k,j]))
```

The eliminated pivot slot does not execute this multiply/subtract. For each
right-hand side, in augmented-column order (`c` first, then the columns of
`I`), back substitute rows from `N` down to zero. At row `i`, left-fold
`RN(a[i,j] * x[j])` into an accumulator initialized to positive zero for
`j = i+1..N` in ascending order, then evaluate
`x[i] = RN((rhs[i] - acc) / a[i,i])`. A zero pivot/divisor or nonfinite
intermediate fails. The first solution is `z_direct`; call the remaining block
`X`, not `K^-1`, until Section 7.4.4 certifies it.

NumPy array storage and explicit scalar `numpy.float64` operations are
permitted. NumPy linear-algebra routines, vectorized or threaded reductions,
BLAS, LAPACK, fused multiply-add, hidden reassociation, and
implementation-defined extended accumulators are forbidden for these replay
values. `H_replay` is a deterministic floating-point replay surrogate; it is
not substituted for the exact-real operator in any numerical certificate. A
receipt records both replay identifiers and the runtime closure.

#### 7.4.2 Outward interval arithmetic

The interval arithmetic identifier is
`binary64-nextafter-outward-scalar-interval-v1`. A finite binary64 point `x`
is represented by `[x,x]`. Each scalar endpoint `+`, `-`, `*`, or `/` is first
rounded to binary64 under Section 7.1 and then widened by one
`nextafter` step toward negative infinity for a lower bound or positive
infinity for an upper bound. Addition and subtraction use their monotone
endpoint formulas. Multiplication and division evaluate all four endpoint
corners and take the minimum lower and maximum upper bounds; a divisor
interval containing zero fails. Absolute-value and row-sum upper bounds are
formed outward in ascending canonical index order. Every interval bound and
intermediate MUST remain finite. NaN, infinity, overflow, an inverted interval,
or a nonpositive required denominator fails closed.

The certificate uses only these scalar interval operations. It does not use an
interval square root, BLAS, LAPACK, a vectorized reduction, or the scalar
replay result as an unproved oracle.

The exact-operator enclosure identifier is
`binary64-outward-interval-qeq-assembly-distinct-image-v1`. Initialize every
off-diagonal entry of `H_interval` to the singleton `[+0,+0]` and every
diagonal entry to the singleton interval containing the stored `eta`. Visit
the full globally canonical edge sequence. For each distinct-image edge
`(i,j,n,w)`, outward-add the singleton `[w,w]` to both
`H_interval[i,j]` and `H_interval[j,i]`. No endpoint pair is aggregated before
these operations. The resulting symmetric interval matrix encloses the
mathematical real sum of all stored binary64 weights, including sums that
differ from `H_replay` after binary64 accumulation.

Construct `K_interval` from `H_interval`, singleton `[+1,+1]` constraint
entries, and singleton `[+0,+0]` in the lower-right corner. Every certificate,
matrix-norm bound, and KKT residual below consumes `H_interval` or
`K_interval`; only deterministic replay and construction of the Gaussian
candidate consume the point matrices `H_replay` and `K_replay`.

#### 7.4.3 SPD certificate

The SPD certificate identifier is
`binary64-outward-interval-ldlt-positive-pivot-v1`. Apply unpivoted interval
`LDL^T` to `H_interval` in canonical row/column order. Set `L[j,j]=1` and
compute:

```text
D[j] = H[j,j] - sum_{k=0}^{j-1} L[j,k] * L[j,k] * D[k]

L[i,j] = (H[i,j]
          - sum_{k=0}^{j-1} L[i,k] * L[j,k] * D[k]) / D[j]
          for i = j+1..N-1
```

Every product, sum, subtraction, and division is the outward interval
operation in Section 7.4.2 and every sum visits `k` in ascending order. The
lower bound of every `D[j]` MUST be strictly positive before it is used as a
divisor. This proves all exact-real `LDL^T` pivots for every point matrix
enclosed by `H_interval`, including the payload's exact-real operator, are
positive; an interval containing zero is an inconclusive failure, never a
pass. Only this result sets `spd_certified = true` and
`positive_definite_when_checked = true`.

#### 7.4.4 Right-inverse and forward-error certificates

Let `X` be the Gaussian block associated with the identity right-hand sides
of `K_replay`. Using `K_interval`, point intervals for the stored binary64
entries of `X`, and canonical scalar dot products, form:

```text
R = I - K X
r_upper = upper_bound(||R||_inf)
```

Require `r_upper < 1` strictly. Then the right-inverse certificate identifier
`binary64-outward-neumann-right-inverse-inf-v1` proves:

```text
denom_lower = down(1 - r_upper)                         # require > 0
inverse_norm_upper = up(||X||_inf_upper / denom_lower)
kappa_upper = up(||K||_inf_upper * inverse_norm_upper)
```

The Neumann argument is `K^-1 = X (I-R)^-1`, so
`||K^-1||_inf <= inverse_norm_upper`. Only this result sets
`kkt_inverse_certified = true`. An unqualified norm of `X` is not a condition
number and MUST NOT be reported as one.

Using the same outward matrix-vector dot products, form upper bounds on the
source and direct KKT residual infinity norms:

```text
source_residual_upper = upper_bound(||K z - c||_inf)
direct_residual_upper = upper_bound(||K z_direct - c||_inf)

source_state_forward_error_upper =
    up(inverse_norm_upper * source_residual_upper)
direct_state_forward_error_upper =
    up(inverse_norm_upper * direct_residual_upper)
```

For the condition gate, form a strictly positive downward lower bound on
`||K||_inf * ||z||_inf + ||c||_inf`, then:

```text
source_beta_upper = up(source_residual_upper / beta_den_lower)
condition_term_upper = up(up(binary64(8) * kappa_upper)
                          * source_beta_upper)
```

Require `source_beta_upper <= kkt_limit` inclusively. This certified gate is
in addition to, and does not reuse, the rounded replay `beta` gate in Section
7.3.

Require, strictly:

```text
condition_term_upper < binary64(0.25)
```

This is conservative rather than an estimate. If `a = kappa*beta`, the
standard normwise residual relation gives relative forward error at most
`2a/(1-a)` when `a < 1`. The strict gate implies `a < 1/32`, for which
`2a/(1-a) < 8a`; using upper bounds preserves that implication.

Let `q_direct` be the first `N` entries of `z_direct`. Form outward:

```text
source_direct_charge_difference_upper =
    upper_bound(||source_charge - q_direct||_inf)

source_charge_forward_error_upper =
    up(source_direct_charge_difference_upper
       + direct_state_forward_error_upper)

charge_scale_upper =
    max(1, up(||q_direct||_inf + direct_state_forward_error_upper))

direct_agreement_allowance_upper =
    up(max(binary64(5e-12), condition_term_upper) * charge_scale_upper)
```

Require both, inclusively:

```text
direct_state_forward_error_upper <= direct_agreement_allowance_upper
source_charge_forward_error_upper <= direct_agreement_allowance_upper
```

The second inequality is a certified triangle bound to the exact KKT charge,
not merely agreement between two potentially inaccurate vectors.

A bounded pass records the exact fields
`interval_arithmetic_algorithm`, `operator_interval_assembly_algorithm`,
`spd_certificate_algorithm`,
`kkt_inverse_certificate_algorithm`, `spd_certified`,
`kkt_inverse_certified`, `kkt_right_inverse_residual_inf_upper`,
`kkt_inverse_norm_inf_upper`, `kkt_condition_inf_upper`,
`source_kkt_residual_inf_upper`, `source_kkt_beta_upper`,
`direct_kkt_residual_inf_upper`, `source_state_forward_error_inf_upper`,
`direct_state_forward_error_inf_upper`,
`source_direct_charge_difference_inf_upper`,
`source_charge_forward_error_inf_upper`, and
`direct_agreement_allowance_inf_upper`. Nonfinite bounds, scalar replay
failure, interval-certificate failure, or either failed inequality fails
bounded qualification.

Dense assembly, exhaustive standard-basis sparse/dense comparison, scalar
replay, interval SPD certification, right-inverse certification, and certified
direct KKT agreement are mandatory for bounded C0 fixtures only. A frame with
`N > 256` is not a format or structural-verifier failure merely because it is
outside this cap. It may pass canonical-envelope, geometry, invariant, and
scalable sparse source-solution checks, but its receipt MUST set:

```text
bounded_direct_dense_qualified = false
scalable_numerical_qualified = false
spd_certified = false
kkt_inverse_certified = false
positive_definite_when_checked = null
```

For an above-cap frame, every bounded certificate algorithm identifier and
metric is `null`. Those fields remain false/null until a separate scalable
qualification receipt or independently activated large-scale reference
protocol is bound. Schema conformance, sparse replay, or a bounded-fixture
result MUST NOT silently claim dense/direct or scalable numerical
qualification for an unbounded production-size frame.

## 8. Current-frame logical demand graph

The logical demand graph is derived only after the explicit-image operator has
passed. Construct the sorted set of unique undirected endpoint pairs
`(edge_lo_id, edge_hi_id)` from this frame. Image multiplicity is collapsed at
this stage only. `counts.logical_pairs` MUST equal the size of that set.

For two simultaneous PCG search directions, each endpoint supplies its
`s`-direction and `t`-direction scalar to the other endpoint. The canonical
side record is closed ASCII JSON with exactly:

```text
schema = "waferqeq.qeq-logical-demand-graph"
version = 2
status = "development-candidate-unactivated"
evidence_eligible = false
frame_manifest_sha256 = <canonical frame-manifest SHA-256>
basis = "current-frame-distinct-nonself-endpoint-pairs"
future_frame_access = false
placement_applied = false
image_multiplicity_collapsed = true
payload_fields = ["search_direction_s", "search_direction_t"]
payload_scalar = "binary32"
payload_words_per_source = 2
demands = [
  {
    "source_atom_id": <atom ID>,
    "consumer_atom_ids": [<strictly increasing neighboring atom IDs>]
  }
]
```

Demand objects are in strictly increasing source-atom order. Consumer IDs are
sorted, unique, nonself, and refer to atoms in this frame. Only sources with
at least one consumer are present. Every unique undirected logical pair
produces the two corresponding directed source/consumer relations.

The record uses the same duplicate-key, no-JSON-float, recursively closed,
sorted-key, compact ASCII serialization as the frame manifest. Its SHA-256 is
over those canonical bytes. It is a side record, not a third file in the
two-file frame envelope; a later verifier receipt binds the frame-manifest and
demand-graph hashes without introducing a frame self-cycle.

Constructing a union over later trajectory frames, consulting a next-frame
neighbor list, or applying a PE placement during this derivation is forbidden.

## 9. Independent raw-source verifier boundary

There are two distinct checks:

1. **Envelope self-consistency** checks canonical JSON, schema, hashes, binary
   layout, invariants, geometry, sparse action, dual-RHS relations, charge,
   and the current-frame demand graph. For `N <= 256`, bounded qualification
   additionally checks exhaustive bitwise sparse/dense action and the direct
   reference path in Section 7.4.
2. **Independent raw-source reconstruction** separately parses the immutable
   raw frame and reconstructs the candidate without importing, calling, or
   copying the producer's parser, builder, edge canonicalizer, geometry
   legality helper, sparse-action helper, or demand-graph builder.

A caller-digest-bound envelope self-consistency pass MUST receive a
caller-supplied expected canonical frame-manifest SHA-256 and compare it to the
manifest bytes before parsing or claiming a pass. The C0 tool cannot establish
the provenance of a bare digest value. Every C0 pass receipt therefore has:

```text
authoritative = false
expected_manifest_sha256_supplied = true
expected_manifest_sha256_match = true
expected_digest_provenance_verified = false
verification_scope = "caller-digest-bound-envelope-self-consistency-only"
```

A digest selected from the same unbound input can test content consistency but
cannot confer authority. An authoritative receipt additionally requires a
separately authenticated or preregistered expectation artifact and trust-root
binding; that elevation is outside C0. Without a caller-supplied expected
digest, the tool may report parse diagnostics but MUST NOT issue a passing
receipt.

The receipt runtime closure MUST bind the SHA-256 of the independent verifier
source, this normative document, and the normative JSON Schema in
`verifier_source_sha256`, `normative_spec_sha256`, and
`normative_schema_sha256`, respectively. It also records the Python, NumPy, and
platform versions, the rounding-probe identifier, and the frozen
bounded-fixture atom cap. Changing any of those inputs changes the auditable
closure even though the envelope version remains 2.

Passing the first check does not prove the source was represented exactly.
Accordingly either explicit-integer-v2 frame has:

```text
source_exact_representation_candidate = true
source_reconstruction_verified = false
```

The diagnostic-v1 branch instead has:

```text
source_exact_representation_candidate = false
source_reconstruction_verified = false
```

The second check produces a separate receipt binding at least the raw-frame
hash, canonical frame-manifest hash, canonical payload hash, verifier source
closure, and pass/fail result. It does not mutate either frame file. Only that
receipt, an explicit-integer-v2 image authority, completed provenance review,
and an activated acquisition protocol can support later source-exact
language.

## 10. Version-1 explicit-image limitation

`WAFERQEQ_QEQ_SYSTEM` v1 records a source displacement but no integer lattice
image. Distinct periodic images of one atom pair can survive as distinct
displacements, but the integer image identity cannot in general be recovered
uniquely and source-exactly from wrapped positions and displacement:

- skew restricted-triclinic cells invalidate componentwise box-length logic;
- minimum-image rounding has boundary and tie conventions;
- a source displacement can contain binary64 coordinate-generation rounding;
  and
- self-image orientation is not recoverable from endpoint order.

Therefore v1 input MUST NOT be promoted by applying `round`, `rint`, a generic
minimum-image routine, or the unresolved reconstruction in
`reaxff_qeq.py`. A derived v1 candidate is marked
`displacement-derived-v1-diagnostic`, has
`source_exact_representation_candidate = false`, remains evidence-ineligible,
cannot receive a passing raw-source reconstruction receipt, and cannot support
a source-exact claim. The v1 convention that a self-image entry contributes
twice to a dense diagonal is not imported into v2; v2 rejects self entries.

## 11. Claim limits

The fixed claim boundary means exactly:

- `source_exact_representation_candidate = true`: an explicit-integer-v2
  envelope carries the identity needed to be a source-exact candidate, not
  that source exactness has been proved;
- `source_exact_representation_candidate = false`: the diagnostic-v1 envelope
  irreversibly lacks integer image identity and has no source-exact evidence
  path;
- `source_reconstruction_verified = false`: independent raw-source replay has
  not been attested inside this self-hash-free envelope;
- `chemistry_accuracy_claimed = false`: no chemical fidelity, parameter,
  force, energy, or dynamics conclusion follows;
- `workload_partitioned = false`: the frame has not entered a sealed
  development, transduction, validation, held-out, or persistent cohort;
- `simulator_used = false`; and
- `device_used = false`.

Synthetic fixtures validate software contracts only. A valid v2 envelope is
not publishable experimental evidence by itself and is not a WSE-3 result.

## 12. Mandatory rejection and C0 kill gates

A conforming implementation fails closed. It MUST reject at least:

- noncanonical manifest bytes, duplicate or unknown JSON keys, JSON floating
  tokens, non-ASCII content, unsafe paths, symlinks, or hash disagreement;
- wrong magic/version/reserved/counts, arithmetic overflow, descriptor-order
  drift, padding, truncation, trailing bytes, overlapping blocks, or an
  unhashed byte;
- a nonfinite scalar, invalid integer range, unsorted/duplicate atom identity,
  invalid atom type/element, inconsistent element or parameter bits within
  one atom type, nonpositive `eta`/`gamma`, nonpositive `edge_weight`, or
  invalid PBC byte;
- a nonpositive-volume or structurally invalid restricted cell, invalid
  cutoff including negative-zero `c_lo`, noncanonical periodic wrapped
  position, any periodic face-height gate failure including equality, invalid
  image on a nonperiodic axis, displacement-bound failure, or an edge outside
  the inclusive upper cutoff;
- a self edge, a duplicate complete edge key, survival of both endpoint/image
  orientations for one full source-bit record, or loss of a distinct periodic
  image;
- a source/Wafer RHS sign mismatch, invalid `source_u`, zero/unsafe `t`
  denominator, all-zero `chi`, invalid tolerance or solver counts, failed
  source convergence, charge reconstruction, nonneutrality, stationarity
  failure, any nonfinite reference intermediate, or sparse/dense/direct
  disagreement;
- an empty/nonempty previous-frame digest inconsistent with `frame_index`, or
  an image authority inconsistent with the source-format version;
- a demand graph whose logical-pair count differs, which retains self traffic,
  omits a current-frame neighbor, uses future-frame information, collapses
  images before operator validation, or applies placement;
- acceptance of any registered manifest or payload mutation;
- a raw-source verifier sharing producer authority or claiming a v1-derived
  image to be source exact; or
- any attempt to change `source_reconstruction_verified`, evidence
  eligibility, or another fixed claim-boundary value inside this v2 manifest.

C0 stops if both endpoint/image orientations or a duplicate complete key
survive for one full source-bit edge record, independent sparse and dense
actions disagree, a registered mutation is
accepted, source and normalized signs cannot be reconstructed, the independent
verifier shares producer authority, or a v1-derived image is promoted. The
failure is retained. It does not authorize a format change after inspecting
protected outcomes, a tolerance relaxation, image deduplication, or stronger
claim language.
