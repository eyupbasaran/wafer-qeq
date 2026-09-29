"""Reapply unchanged chemistry gates to preserved pilot arrays, without a solve."""
from dataclasses import asdict
import json
from pathlib import Path

import numpy as np

import reference as ref

HERE = Path(__file__).resolve().parent


def main():
    report = json.loads((HERE / 'tolerance-pilot-v1.json').read_text())
    assert ref.sha(HERE / 'tolerance-pilot-v1.npz') == report['npz_sha256']
    frozen = ref.load_frozen_inputs()
    records = []
    with np.load(HERE / 'tolerance-pilot-v1.npz', allow_pickle=False) as data:
        for name, entry in report['arrays'].items():
            assert list(data[name].shape) == entry['shape'] and data[name].dtype.name == entry['dtype']
            assert ref.array_sha(data[name]) == entry['sha256']
        for ti, rtol in enumerate((5e-6, 1e-6)):
            for rows in (1, 3):
                key, prefix = f'rtol-{rtol:.0e}-R{rows}', f't{ti}_r{rows}_'
                case = report['cases'][key]
                gate = asdict(frozen.m1.validate_candidate(frozen.prepared,
                    data[prefix + 'q'], float(data[prefix + 'lambda_fp32']), total_charge=0.0))
                assert gate == case['metrics']
                assert np.array_equal(data[prefix + 'stats'], case['stats'])
                assert np.all(data[prefix + 'fresh_residual2'] <= data[prefix + 'threshold2'])
                records.append({'case': key, 'stats': case['stats'], 'chemistry': gate,
                                'all_science_gates': 'passed'})
    result = {'status': 'four-preserved-host-candidates-revalidated', 'cases': records,
        'pilot_report_sha256': ref.sha(HERE / 'tolerance-pilot-v1.json'),
        'pilot_npz_sha256': report['npz_sha256'],
        'validation': 'Reapplication of the unchanged authoritative chemistry gate to saved arrays; not a separate solver implementation.',
        'device_execution': False, 'additional_host_solves': False}
    with (HERE / 'tolerance-pilot-local-recheck-v1.json').open('x') as f:
        json.dump(result, f, indent=2, sort_keys=True)
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
