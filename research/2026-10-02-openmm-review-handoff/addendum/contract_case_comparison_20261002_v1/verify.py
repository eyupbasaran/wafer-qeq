"""Bind the synthesis to preserved primary records, without executing either solver."""
import datetime as dt
import hashlib
import json
from pathlib import Path

R = Path(__file__).resolve().parent
W = R.parent


def main():
    def read(path):
        return json.loads((W/path).read_text(encoding='utf-8'))
    root = 'conp_setup_force_repair_20261002_v1/'
    protocol = read(root+'protocol.json')
    result = read(root+'RESULTS.json')
    audit = read(root+'RELEASE_AUDIT.json')
    native = read('conp_lammps_native_20261002_v1/protocol.json')
    assert result['all_passed'] and audit['status'] == 'PASS_WITH_STATIC_ONLY_SCOPE'
    assert len(audit['native_runs']) == 7 and all(x['returncode'] == 0 for x in audit['native_runs'])
    assert audit['changed_source_files'] == ['src/fix_conp_ME.cpp']
    assert all(x['charge_xyz_electrostatic_words_unchanged'] for x in audit['comparisons'])
    minimal = next(x for x in result['cases'] if x['case'] == 'minimal')
    assert minimal['max_original_full_force_difference'] == 105.91671258547832
    assert minimal['repaired_full_force_error'] == minimal['original_nonbonded_force_error'] == 0
    assert minimal['bonds'] == 2 and minimal['angles'] == 1
    assert all(x['max_absolute_force_difference_kcal_mol_angstrom'] < 1.63e-9
               for x in audit['independent_bonded_energy_finite_differences'])
    assert max(x['max_scaled_force_error'] for x in audit['comparisons']) < 8.2e-14
    assert native['sources']['plugin_commit'] == '551b0a9c96a9fbd529795da3b2c82b4c7cbe103a'
    assert native['sources']['lammps_commit'] == '6fd8b2b1772cd1f9cb0addd956df03401d35d193'
    assert protocol['minimal_fixture']['units'] == 'real'
    assert protocol['minimal_fixture']['native_check'] == 1e-8
    paths = [root+x for x in ['protocol.json','RESULTS.json','RELEASE_AUDIT.json','setup-force-only.patch','SOURCE_MANIFEST.json']]
    paths += ['conp_lammps_native_20261002_v1/protocol.json',
              'conp_neutrality_feasibility_20261002_v1/DECISION.md',
              'openmm_disordered_zero_20261002_v2/AUDIT.json',
              'openmm_disordered_pair_20261002_v1/AUDIT.json',
              'openmm_manuscript_20261002_v1/EVIDENCE_MAP.json']
    data = {'utc':dt.datetime.now(dt.timezone.utc).isoformat(),
            'status':'SYNTHESIS_BOUND_TO_SAVED_RECORDS',
            'review_sha256':hashlib.sha256((R/'REVIEW.md').read_bytes()).hexdigest(),
            'primary_sources':[{'path':p,'sha256':hashlib.sha256((W/p).read_bytes()).hexdigest(),
                               'bytes':(W/p).stat().st_size} for p in paths],
            'native_runs_reconciled':7,'source_files_changed_by_force_repair':1,
            'new_solver_calls':0,'new_MD_steps':0,
            'scope':'Saved result and audit reconciliation, not a re-execution, independent external review or certification of the current LAMMPS package.'}
    with (R/'EVIDENCE.json').open('x',encoding='utf-8') as f:
        json.dump(data,f,indent=2)
    print(json.dumps({k:v for k,v in data.items() if k!='primary_sources'},indent=2))


if __name__ == '__main__':
    main()
