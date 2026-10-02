"""Existing official API on one frozen disordered electrode geometry; no dynamics."""
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import struct
import sys

R = Path(__file__).resolve().parent
W = R.parent
spec = importlib.util.spec_from_file_location('official_fixture', W / 'openmm_official_response_challenge_20261002_v1/worker.py')
P = importlib.util.module_from_spec(spec)
spec.loader.exec_module(P)


def main():
    seed = int(sys.argv[1])
    group = sys.argv[2]
    pro = json.loads((R / 'protocol.json').read_text(encoding='utf-8'))
    assert seed in pro['seeds'] and group in pro['groups'] and P.mm.__version__ == '8.6.1'
    geometry_path = R / ('geometry-' + str(seed) + '.json')
    raw = geometry_path.read_bytes()
    geometry = json.loads(raw)
    flat = [x for position in geometry['positions_nm'] for x in position]
    assert hashlib.sha256(struct.pack('<60000d', *flat)).hexdigest() == geometry['position_words_sha256']
    assert len(geometry['positions_nm']) == pro['N'] == 20000
    indices = [-1] if group == 'pcg-cold-control' else pro['indices']
    owners = None
    for point, index in enumerate(indices):
        u = pro['half_bias_kj_mol_e'] + index * pro['half_increment_kj_mol_e']
        if owners is None:
            owners = P.create(pro['n'], u, 0.0, 1.01, 'cg' if group == 'cg-warm' else 'pcg')
            owners[3].setPositions([P.mm.Vec3(*v) for v in geometry['positions_nm']])
        else:
            for plane in range(2):
                owners[1].setElectrodeParameters(plane, owners[4][plane], -u if plane == 0 else u, .08 * (1 if plane == 0 else 1.01), 0)
            owners[1].updateParametersInContext(owners[3])
        q = list(owners[1].getCharges(owners[3]).value_in_unit(P.unit.elementary_charge))
        assert len(q) == pro['N'] and all(math.isfinite(x) for x in q)
        assert owners[3].getStepCount() == 0
        alpha, nx, ny, nz = owners[1].getPMEParametersInContext(owners[3])
        assert [nx, ny, nz] == pro['pme']['mesh']
        print(json.dumps({'seed': seed, 'group': group, 'point': point, 'index': index,
                          'n': pro['n'], 'N': pro['N'], 'platform': 'Reference', 'version': P.mm.__version__,
                          'step_count': 0, 'target_low': -u, 'target_high': u,
                          'width_factor': 1.01, 'tolerance': 1e-4, 'mesh': [nx, ny, nz],
                          'alpha_reported': str(alpha), 'geometry_file_sha256': hashlib.sha256(raw).hexdigest(),
                          'position_words_sha256': geometry['position_words_sha256'],
                          'charges_e': q}), flush=True)


if __name__ == '__main__':
    main()
