"""One cold charge call, previously frozen geometry, existing official Reference."""
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import struct
import sys

R = Path(__file__).resolve().parent
W = R.parent
spec = importlib.util.spec_from_file_location('existing_official', W / 'openmm_official_response_challenge_20261002_v1/worker.py')
P = importlib.util.module_from_spec(spec)
spec.loader.exec_module(P)


def main():
    seed, group_name = int(sys.argv[1]), sys.argv[2]
    pro = json.loads((R / 'protocol.json').read_text(encoding='utf-8'))
    assert seed in pro['seeds'] and P.mm.__version__ == '8.6.1'
    group = next(x for x in pro['groups'] if x['name'] == group_name)
    path = W / pro['geometry_source'] / ('geometry-' + str(seed) + '.json')
    data = path.read_bytes()
    geometry = json.loads(data)
    assert geometry['seed'] == seed and len(geometry['positions_nm']) == pro['N']
    flat = [x for p in geometry['positions_nm'] for x in p]
    assert hashlib.sha256(struct.pack('<60000d', *flat)).hexdigest() == geometry['position_words_sha256']
    u = group['half_potential_kj_mol_e']
    owners = P.create(pro['n'], u, 0.0, pro['width_factor'], group['method'])
    owners[3].setPositions([P.mm.Vec3(*p) for p in geometry['positions_nm']])
    reported_tolerance = owners[1].getCGErrorTolerance().value_in_unit(P.unit.kilojoule_per_mole / P.unit.elementary_charge)
    assert reported_tolerance == pro['tolerance_kj_mol_e']
    q = list(owners[1].getCharges(owners[3]).value_in_unit(P.unit.elementary_charge))
    assert len(q) == pro['N'] and all(math.isfinite(x) for x in q)
    assert owners[3].getStepCount() == 0
    assert owners[3].getPlatform().getName() == 'Reference'
    alpha, nx, ny, nz = owners[1].getPMEParametersInContext(owners[3])
    assert [nx, ny, nz] == [400, 400, 128]
    print(json.dumps({'seed': seed, 'group': group_name, 'method': group['method'],
                      'mode': 'cold', 'charge_solver_calls': 1, 'contexts': 1,
                      'n': pro['n'], 'N': pro['N'], 'step_count': 0,
                      'version': P.mm.__version__, 'platform': 'Reference',
                      'target_low': -u, 'target_high': u, 'tolerance': pro['tolerance_kj_mol_e'],
                      'fixed_charges': 0, 'external_field': [0, 0, 0], 'charge_constraint_target': 0,
                      'width_factor': pro['width_factor'], 'mesh': [nx, ny, nz], 'alpha_reported': str(alpha),
                      'geometry_sha256': hashlib.sha256(data).hexdigest(),
                      'position_words_sha256': geometry['position_words_sha256'],
                      'charges_e': q}), flush=True)


if __name__ == '__main__':
    main()
