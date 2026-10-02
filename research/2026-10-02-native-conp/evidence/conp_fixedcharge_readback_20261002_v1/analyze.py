"""Independent exact-arithmetic acceptance over the fresh force-only readback."""
from fractions import Fraction as F
import importlib.util
import json
import math
from pathlib import Path
from run import ROOT,OLD,SCALE,dump,sha,word,reference
from guard import now

path=ROOT.parent/'conp_native_reproduction_20261002_v1/verify.py'
spec=importlib.util.spec_from_file_location('word_oracle',path);oracle=importlib.util.module_from_spec(spec);spec.loader.exec_module(oracle)
def rational(x):return F(x)
def gate(rows,targets):
    errors=[];accepted=True
    for i,v in targets.items():
        q,e=word(rows[i]['q']),word(rows[i]['ep'])
        expected=oracle.mul(q,v);difference=abs(oracle.rational(oracle.sub(expected,e)))
        denom=max(abs(oracle.rational(expected)),abs(oracle.rational(e)))
        bound=oracle.rational(oracle.rounded(denom*F(1e-8)))
        errors.append(difference/denom if denom else F(0));accepted=accepted and difference<=bound
    return accepted,float(max(errors))
def main():
    index=json.loads((ROOT/'COHORT_INDEX.json').read_text());assert len(index['names'])==22
    source=json.loads((SCALE/'RESULTS.json').read_text());byname={r['name']:r for r in source['rows']}
    records=[]
    for name in index['names']:
        d=ROOT/'runs'/name;meta=json.loads((d/'identity.json').read_text());rec=json.loads((ROOT/(name+'.json')).read_text())
        assert rec['returncode']==0 and sha(ROOT/(name+'.stdout'))==rec['stdout']['sha256'] and sha(d/'fixed.data')==meta['data_sha256']
        assert sha(d/'input.in')==meta['input_sha256'] and sha(Path(meta['binary']))==meta['binary_sha256']
        assert 'FIXED_CHARGE_READBACK_COMPLETE' in (ROOT/(name+'.stdout')).read_text()
        rows,_=dump(d/'endpoint.dump');refs,_=dump(ROOT/'runs'/('qual-'+meta['case'])/'endpoint.dump')
        assert all(word(r['q'])==meta['q_words'][str(i)] and all(math.isfinite(x) for x in [r['q'],r['ep'],*r['force'],*r['xyz']]) for i,r in rows.items())
        assert all(list(map(word,r['xyz']))==list(map(word,refs[i]['xyz'])) for i,r in rows.items())
        mutant=name.startswith('mutant-')
        targetname=meta['case']+'-upstream-kp00' if mutant else name
        pots=[s.split() for s in (SCALE/(targetname+'.stdout')).read_text().splitlines() if s.startswith('AUDIT_POT ')]
        targets={int(z[1]):word(float.fromhex(z[4])) for z in pots};assert len(targets)==32
        accepted,rel=gate(rows,targets)
        if mutant:assert not accepted
        else:assert accepted==byname[name]['accepted']
        qdiff=[F(rows[i]['q'])-F(refs[i]['q']) for i in range(1,33)]
        fdiff=[F(rows[i]['force'][j])-F(refs[i]['force'][j]) for i in [33,34] for j in range(3)]
        fref=[F(refs[i]['force'][j]) for i in [33,34] for j in range(3)]
        phi=[F(rows[i]['ep'])/F(rows[i]['q'])/(F(23.060549)/2)-(-1 if rows[i]['type']==1 else 1) for i in range(1,33)]
        average=sum(phi)/32
        projected=math.sqrt(float(sum((p-average)**2 for p in phi)/32))
        edeviation=sum(F(r['ep']) for r in rows.values())-sum(F(r['ep']) for r in refs.values())
        records.append({'name':name,'case':meta['case'],'negative_control':mutant,'fresh_native_gate_pass':accepted,'max_relative_potential_error':rel,
          'projected_potential_rms_volt':projected,'max_charge_deviation_e':float(max(map(abs,qdiff))),
          'charge_deviation_rms_e':math.sqrt(float(sum(x*x for x in qdiff)/32)),
          'solute_force_rms_deviation_kcal_per_mol_angstrom':math.sqrt(float(sum(x*x for x in fdiff)/6)),
          'solute_force_relative_L2_deviation':math.sqrt(float(sum(x*x for x in fdiff)/sum(x*x for x in fref))),
          'electrostatic_energy_deviation_kcal_per_mol':float(edeviation),'endpoint_sha256':sha(d/'endpoint.dump')})
    out={'status':'PASS_FRESH_FORCE_ONLY_READBACK_AUDIT','generated_utc':now().isoformat(),'source_hashes':{'protocol':sha(ROOT/'protocol.json'),'analyzer':sha(Path(__file__)),'word_oracle':sha(path),'scale_results':sha(SCALE/'RESULTS.json')},
      'all_20_acceptance_verdicts_reproduced':True,'all_saved_charge_and_coordinate_words_preserved':True,'both_finite_mutants_rejected':True,
      'limitations':['One small geometry, two charge patterns; not 20 independent applications','Same underlying pair force and PPPM family, not independent physics implementation','Inverse endpoint is an accurate numerical reference, not exact truth','No MD, no observable trajectory claim; small numerical-gate failures alone do not prove application materiality'],
      'rows':records}
    with (ROOT/'RESULTS.json').open('x',encoding='utf-8') as f:json.dump(out,f,indent=2)
    print(json.dumps({k:v for k,v in out.items() if k!='rows'}))
    for r in records:print(json.dumps(r))
if __name__=='__main__':main()
