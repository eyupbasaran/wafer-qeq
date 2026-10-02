"""Small, operator-free consistency checks for constrained charge endpoints.

These checks can prove a violation, but cannot generally certify a solver.
Inputs must belong to the explicitly stated fixed-operator fixture contract.
"""
from fractions import Fraction
import math
import struct


def _finite(values):
    values = tuple(float(v) for v in values)
    if not values or not all(math.isfinite(v) for v in values):
        raise ValueError('A nonempty finite represented-float vector is required')
    return values


def _projected_squared(values):
    exact = tuple(Fraction(v) for v in values)
    mean = sum(exact)/len(exact)
    return sum((v-mean)**2 for v in exact)/len(exact)


def zero_charge_witness(charges, electrode_potentials, tolerance):
    """Only for q=0, zero fixed charges/field, and total-charge projection.

    Coulomb/Gaussian/Thomas-Fermi quadratic terms have zero gradient at q=0.
    Therefore the exact represented-input projected gradient is -P*potential.
    This does not apply when fixed charges or external fields are present.
    """
    q = _finite(charges)
    v = _finite(electrode_potentials)
    if len(q) != len(v):
        raise ValueError('Charge and target vector lengths differ')
    if not math.isfinite(tolerance) or tolerance <= 0:
        raise ValueError('Positive finite tolerance required')
    if any(x != 0 for x in q):
        return {'verdict':'not_applicable_nonzero_charge','certifies_acceptance':False}
    rms2 = _projected_squared(v)
    tol2 = Fraction(float(tolerance))**2
    return {'verdict':'proven_violation' if rms2 > tol2 else 'no_violation_detected',
            'rms_squared_exact':str(rms2),'tolerance_squared_exact':str(tol2),
            'rms_over_tolerance_squared':float(rms2/tol2),
            'certifies_acceptance':False}


def identical_charge_pair_witness(charges_a, charges_b, potentials_a, potentials_b, tolerance):
    """Same geometry/operator/fixed charges and same total-charge constraint.

    If q_a and q_b are word-identical, projected gradients differ by exactly
    -P*(v_b-v_a). If its RMS exceeds2tol, both cannot satisfy the contract.
    This proves at least one violation, not which endpoint is wrong.
    """
    qa,qb,va,vb=map(_finite,[charges_a,charges_b,potentials_a,potentials_b])
    if len({len(qa),len(qb),len(va),len(vb)}) != 1:
        raise ValueError('All vector lengths must match')
    if not math.isfinite(tolerance) or tolerance <= 0:
        raise ValueError('Positive finite tolerance required')
    if any(struct.pack('>d',a) != struct.pack('>d',b) for a,b in zip(qa,qb)):
        return {'verdict':'not_applicable_different_charges','certifies_acceptance':False}
    differences=tuple(Fraction(b)-Fraction(a) for a,b in zip(va,vb))
    mean=sum(differences)/len(differences)
    rms2=sum((d-mean)**2 for d in differences)/len(differences)
    radius2=4*Fraction(float(tolerance))**2
    return {'verdict':'proven_inconsistent_pair' if rms2 > radius2 else 'no_contradiction_detected',
            'target_difference_rms_squared_exact':str(rms2),
            'two_tolerance_radius_squared_exact':str(radius2),
            'separation_over_two_tolerances_squared':float(rms2/radius2),
            'certifies_acceptance':False}
