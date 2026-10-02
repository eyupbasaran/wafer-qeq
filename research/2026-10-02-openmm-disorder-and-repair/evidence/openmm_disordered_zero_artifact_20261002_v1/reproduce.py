"""Standalone OpenMM Reference cold-zero audit; no MD or native compilation."""
import argparse
from fractions import Fraction
import gc
import hashlib
import json
import math
import os
from pathlib import Path
import random
import struct
import sys

TAU = 1e-4
N = 20000
POSITION_HASHES = {
    20261002: 'ccb034c77e3d06d55e71d1b728b5ad855bbbd552b50570745d5a7cade95ccdf2',
    91357: '7c63cde80e06679538737166b7c3209b2cecb5eb6dc7f5436b7399db31714a7c',
    271828: '6ff784e95334d02423622aa61327db82658a30bc13d855e464280cccf8254b94',
}


def zero_witness(q, half_potential, tolerance):
    """Only under zero fixed charge/field, symmetric equal-size electrodes, Q=0."""
    if not q or len(q) % 2 or not all(math.isfinite(x) for x in q):
        raise ValueError('Nonempty finite even-length charge vector required')
    if not math.isfinite(half_potential) or not math.isfinite(tolerance) or tolerance <= 0:
        raise ValueError('Finite potential and positive tolerance required')
    if any(x != 0 for x in q):
        return {'verdict': 'not_applicable_nonzero_charge', 'certifies_acceptance': False}
    ratio = abs(Fraction(half_potential) / Fraction(tolerance))
    return {'verdict': 'proven_violation' if ratio > 1 else 'no_violation_detected',
            'exact_residual_over_tolerance': str(ratio), 'certifies_acceptance': False}


def make_positions(seed):
    generator = random.Random(seed)
    positions = []
    for plane in range(2):
        for i in range(100):
            for j in range(100):
                base = [(i+.5)*.288, (j+.5)*.288, 2+(plane-.5)*.288]
                positions.append([x+generator.uniform(-.03*.288, .03*.288) for x in base])
    raw = b''.join(struct.pack('<ddd', *p) for p in positions)
    digest = hashlib.sha256(raw).hexdigest()
    if digest != POSITION_HASHES[seed]:
        raise RuntimeError('Geometry word hash differs; report this portability failure instead of proceeding')
    return positions, digest


def one_call(mm, unit, positions, name, potential, preconditioned):
    system = mm.System()
    system.setDefaultPeriodicBoxVectors(mm.Vec3(100*.288, 0, 0), mm.Vec3(0, 100*.288, 0), mm.Vec3(0, 0, 4))
    force = mm.ConstantPotentialForce()
    for _ in range(N):
        system.addParticle(0)
        force.addParticle(0)
    force.addElectrode(set(range(N//2)), -potential, .08, 0)
    force.addElectrode(set(range(N//2, N)), potential, .08*1.01, 0)
    force.setUseChargeConstraint(True)
    force.setChargeConstraintTarget(0)
    force.setConstantPotentialMethod(mm.ConstantPotentialForce.CG)
    force.setUsePreconditioner(preconditioned)
    force.setCGErrorTolerance(TAU)
    force.setCutoffDistance(.4)
    force.setPMEParameters(6, 400, 400, 128)
    actual_tolerance = force.getCGErrorTolerance().value_in_unit(unit.kilojoule_per_mole/unit.elementary_charge)
    assert actual_tolerance == TAU
    system.addForce(force)
    integrator = mm.VerletIntegrator(.001)
    context = mm.Context(system, integrator, mm.Platform.getPlatformByName('Reference'))
    context.setPositions([mm.Vec3(*v) for v in positions])
    q = list(force.getCharges(context).value_in_unit(unit.elementary_charge))
    assert len(q) == N and context.getStepCount() == 0
    assert context.getPlatform().getName() == 'Reference'
    alpha, nx, ny, nz = force.getPMEParametersInContext(context)
    assert [nx, ny, nz] == [400, 400, 128]
    finding = zero_witness(q, potential, TAU)
    result = {'group': name, 'half_potential_kj_mol_e': potential, 'tolerance_kj_mol_e': actual_tolerance,
              'preconditioned': preconditioned, 'step_count': 0, 'mesh': [nx, ny, nz],
              'finding': finding, 'charge_words_sha256': hashlib.sha256(struct.pack('<20000d', *q)).hexdigest(),
              'charges_e': q}
    del context, integrator, force, system
    gc.collect()
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seed', type=int, choices=list(POSITION_HASHES), default=20261002)
    parser.add_argument('--site', type=Path, help='Optional existing extracted OpenMM site; does not install anything')
    parser.add_argument('--output', type=Path, required=True, help='New JSON path; never overwrites')
    args = parser.parse_args()
    assert not args.output.exists(), 'Output must be a new path'
    os.environ['OPENMM_PLUGIN_DIR'] = str(Path(__file__).resolve().parent / 'plugins-disabled')
    if args.site:
        sys.path.insert(0, str(args.site.resolve()))
    import openmm as mm
    from openmm import unit
    positions, digest = make_positions(args.seed)
    groups = [one_call(mm, unit, positions, name, potential, pcg) for name, potential, pcg in [
        ('pcg-small', .0008, True), ('cg-small', .0008, False), ('pcg-strong', .008, True)]]
    result = {'version': mm.__version__, 'platform': 'Reference', 'seed': args.seed, 'N': N,
              'position_words_sha256': digest, 'charge_solver_calls': 3, 'contexts': 3, 'integration_steps': 0,
              'groups': groups,
              'scope': 'Post-negative cold-start mechanism on exposed disordered synthetic electrodes. Exact all-zero output proves a default-tolerance violation; nonzero controls are not residual-certified. No claim of 1 V response, chemistry, optimized platforms or independent reproduction.'}
    with args.output.open('x', encoding='utf-8') as f:
        json.dump(result, f, indent=2)
    print(json.dumps({**{k: v for k, v in result.items() if k != 'groups'},
                      'findings': {g['group']: g['finding'] for g in groups}}, indent=2))


if __name__ == '__main__':
    main()
