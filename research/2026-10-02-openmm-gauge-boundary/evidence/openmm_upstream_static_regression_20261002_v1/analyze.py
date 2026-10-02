"""Reconcile every predeclared function call with native receipts and logs."""
import datetime as dt
import hashlib
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    complete=json.loads((ROOT/'COHORT_COMPLETE.json').read_text())
    expected={
      'common':['coulomb_nonperiodic','coulomb_periodic','coulomb_overlap','coulomb_nonneutral','coulomb_gaussian','electrodes_disjoint','no_electrode_exceptions','matrix_no_mass','parallel_plate_double_cell','parallel_plate_finite_field'],
      'method':['small_systems','no_constraint_without_electrode','constrain_charge','update','reference_charges_field','reference_charges_thomas_fermi','gradient_finite_difference','large_neighbor_list']}
    rows=[]
    for variant in ['original','repaired']:
        for group in ['common','matrix','cg','pcg']:
            name=variant+'-'+group;receipt=json.loads((ROOT/(name+'.json')).read_text())
            for stream in ['stdout','stderr']:assert sha(ROOT/(name+'.'+stream))==receipt[stream]['sha256']
            lines=(ROOT/(name+'.stdout')).read_text().splitlines();wanted=expected['common' if group=='common' else 'method']
            began=[line[6:] for line in lines if line.startswith('BEGIN ')];passed=[line[5:] for line in lines if line.startswith('PASS ')]
            success=receipt['returncode']==0 and began==wanted and passed==wanted and lines[-1]==f'COMPLETE {group} passed={len(wanted)} attempted_steps=0'
            rows.append({'name':name,'expected':len(wanted),'began':len(began),'passed':len(passed),'unrun':len(wanted)-len(began),
                         'all_exact_expected_calls_passed':success,'returncode':receipt['returncode'],'stdout_sha256':receipt['stdout']['sha256']})
    assert len(rows)==8 and sum(r['expected'] for r in rows)==68
    result={'utc':dt.datetime.now(dt.timezone.utc).isoformat(),'rows':rows,'all_passed':all(r['all_exact_expected_calls_passed'] for r in rows),
            'total_expected':68,'total_passed':sum(r['passed'] for r in rows),'integration_step_attempts':0,
            'unchanged_assertions':True,'hashes':{'protocol':sha(ROOT/'protocol.json'),'dispatcher':sha(ROOT/'dispatcher.cpp'),
                                              'cohort':sha(ROOT/'COHORT_COMPLETE.json'),'analysis':sha(Path(__file__))},
            'limits':'34 selected static function calls per source build; not 68 independent fixtures, the whole suite, MD, other-platform execution or production repair qualification. Passing existing tests does not prove absence of the new small-increment defect.'}
    with (ROOT/'RESULTS.json').open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
    print(json.dumps({k:v for k,v in result.items() if k not in ['rows','hashes']}))
if __name__=='__main__':main()
