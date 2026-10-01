"""Bounded standard-library arithmetic checks of Pro's analytical claims.

No solver, molecular dynamics, candidate import, performance timing, VM access,
or claim of a full-domain implementation qualification is involved.
"""
from datetime import datetime, timezone
from fractions import Fraction
from hashlib import sha256
from pathlib import Path
import json
import struct

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def check(condition, label):
    if not condition:
        raise AssertionError(label)


def fp32_word_fraction(word):
    sign = -1 if word >> 31 else 1
    exponent = (word >> 23) & 255
    fraction = word & ((1 << 23) - 1)
    check(exponent != 255, "finite witness")
    if exponent == 0:
        return Fraction(sign * fraction, 1 << 149)
    mantissa = (1 << 23) + fraction
    power = exponent - 150
    return (Fraction(sign * (mantissa << power), 1) if power >= 0
            else Fraction(sign * mantissa, 1 << -power))


def main():
    output = HERE / "PRO_ARITHMETIC_CHECK.json"
    check(not output.exists(), "fresh evidence namespace")
    now = datetime.now(timezone.utc)
    deadline = datetime(2026, 10, 2, 9, tzinfo=timezone.utc)
    check(now < deadline, "authorized current window")

    # [1, 2^-24, -(1-2^-24), 2^-149], decoded as integers, not float(v).
    words = (0x3F800000, 0x33800000, 0xBF7FFFFF, 0x00000001)
    q = [fp32_word_fraction(w) for w in words]
    unit, subnormal = Fraction(1, 1 << 24), Fraction(1, 1 << 149)
    check(q == [1, unit, -(1-unit), subnormal], "stated witness identity")
    signed = sum(q, Fraction())
    l1 = sum(map(abs, q), Fraction())
    gap = abs(signed) - unit * l1
    check(gap == (1-unit) * subnormal and gap > 0, "exact witness rejects")
    rounded_q = [struct.unpack("!f", struct.pack("!I", w))[0] for w in words]
    rounded_s = sum(rounded_q)
    rounded_l1 = sum(map(abs, rounded_q))
    check(abs(rounded_s) <= float(unit) * rounded_l1, "ordinary FP64 accepts witness")

    # Maximum finite binary32 in units of the least subnormal.
    maximum_word_integer = ((1 << 24) - 1) << 253
    maximum_l1_integer = 3000 * maximum_word_integer
    maximum_scaled_signed = maximum_l1_integer << 24
    check(maximum_word_integer.bit_length() == 277, "individual magnitude width")
    check(maximum_l1_integer.bit_length() == 289, "L1 magnitude width")
    check(maximum_scaled_signed.bit_length() == 313, "scaled comparison width")
    check(maximum_scaled_signed < (1 << 319), "signed 320-bit capacity")
    check(24 + 17 + (3000-1).bit_length() == 53, "normal span 17 sufficient")
    check(24 + 18 + (3000-1).bit_length() == 54, "span 18 fails this sufficient guard")

    reserve = 600 + 15*90 + 18*90 + 180 + 600 + 600
    check(reserve == 4950 and 6*reserve == 29700, "proposed campaign arithmetic")
    full_bound = 2*3600 + 3*3600 + 6*reserve
    start = datetime(2026, 10, 1, 22, 30, 7, tzinfo=timezone.utc)
    window = int((deadline-start).total_seconds())
    check(full_bound > window, "unqualified full plan does not fit")

    sources = [
        "lattice_solver_integration_20261001_v1/campaign.py",
        "lattice_solver_integration_20261001_v1/engines.py",
        "lattice_solver_integration_20261001_v1/io_contract.py",
        "lattice_solver_integration_20261001_v1/PROTOCOL.md",
        "lattice_exact_filter_20261001_v1/candidate.py",
        "lattice_exact_filter_20261001_v1/CORRECTNESS.md",
        "stopping_contract_review_20261001_v1/upstream/fix_qeq_reaxff.cpp",
    ]
    result = {
        "status": "PASS_BOUNDED_ANALYTICAL_CHECKS",
        "created_utc": now.isoformat(),
        "witness_words_hex": [f"{w:08x}" for w in words],
        "witness_exact_accept": False,
        "witness_ordinary_fp64_accept": True,
        "exact_gap_numerator": str(gap.numerator),
        "exact_gap_denominator": str(gap.denominator),
        "accumulator_magnitude_bits": {"individual": 277, "sum": 289, "scaled_comparison": 313},
        "signed_320bit_capacity_sufficient": True,
        "compiled_accumulator_implemented_or_measured": False,
        "n3000_sufficient_normal_exponent_span": 17,
        "campaign_reserve_seconds": reserve,
        "six_campaigns_seconds": 6*reserve,
        "e1_e2_plus_six_campaigns_seconds_excluding_sources": full_bound,
        "window_seconds_at_start": window,
        "fits_full_conservative_plan": False,
        "reviewed_local_source_sha256": {p: sha256((ROOT/p).read_bytes()).hexdigest() for p in sources},
        "scope": "Analytical witness, storage capacity and schedule arithmetic only; not a solver, performance or consumer-need experiment.",
        "new_solver_endpoints": 0,
        "remote_actions": 0,
    }
    with output.open("x", encoding="utf8") as f:
        json.dump(result, f, indent=2, allow_nan=False)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
