# Local range feasibility passes; native guard removal remains unqualified

The exact-rational certificate passes for the frozen 3,000-row H32 and the
prospective domain **x=0 or 2^-28 <= |x| <= 2^32**. The smallest nonzero
coefficient exponent is -52, so the conservative product lattice is 2^-126.
The longest actual row has 448 coefficients. Every multiplication, updated sum,
both Neumaier correction branches, correction accumulation and final addition
has a finite outward upper bound. The largest bound is approximately
1.66411e16, below the binary32 finite limit. The exact rational is retained in
the result; the decimal is descriptive only.

Both q55 and q48 pass the domain check on all 3,000 source input words. No Hx
product or solve was performed. All 1,259,670 original coefficient/coordinate
pairs, 4,000 source initializer objects, and 1,004 current declared source files
were checked. The single bounded certificate process passed in 3.771 seconds.
Nine small unit tests passed again on the final checker revision in 0.325
runner seconds, covering out-of-domain values, zero signs, underflow/overflow
boundaries, every correction branch, cancellation, missing coefficients and
source mutation.

This is a useful sufficient domain, not approval to benchmark unchecked code.
The lower limit is about 3.72529e-9; a future PCG direction with any smaller
nonzero component must explicitly fail this particular certificate. We have
not checked whether evolving solver directions remain in the domain.

The proof assumes stable inputs and separately correctly rounded FP32
operations. Removing result checks could change compiler contraction or
reassociation. General emitted-code equivalence remains unproven. Arbitrary
transient arithmetic/dynamic-memory fault detection is also not equivalent.
No candidate, compiler, runtime, performance or publication claim changed.

Files: `PROOF.md` gives the mathematical induction; `certify.py` implements
inspectable exact rational ceilings; `result-v1/result.json` retains the entire
448-step bound table and source identities.

- Checker SHA-256: `14b5e81cce09da4615c9024b9c06cd29669950bfc7af3b8f14fe25576bb2f8dc`.
- Certificate result SHA-256: `b6bcd49bf3621b340ad6fb6b96a374bee12448ba37dcbcaf99f9dda32524dbc7`.
- Certificate capture result SHA-256: `ffd25475943b0b521147f93372da9d390aa6dd6425aefe72bc7127d33844d910`.
- Final test capture result SHA-256: `27984f524c785632c3786cf272e95d109b5ccbd440b34f67504aad8104bab863`.
