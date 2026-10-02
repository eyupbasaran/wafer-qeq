"""Independent binary64 gate replay and paired fixed-geometry force comparison."""
from fractions import Fraction as F
import importlib.util
import json
import math
from pathlib import Path
from run import ROOT,HELD,PRO,dump,sha,word,number
from guard import now

ORACLE=ROOT.parent/'conp_native_reproduction_20261002_v1/verify.py'
spec=importlib.util.spec_from_file_location('independent_words',ORACLE);O=importlib.util.module_from_spec(spec);spec.loader.exec_module(O)
def rms(xs):return math.sqrt(float(sum(x*x for x in xs)/len(xs)))
def gate(rows,targets):
    accepted=True;errors=[]
    for i,v in targets.items():
        q,e=word(rows[i]['q']),word(rows[i]['ep'])
        expected=O.mul(q,v);diff=abs(O.rational(O.sub(expected,e)))
        denom=max(abs(O.rational(expected)),abs(O.rational(e)))
        limit=O.rational(O.rounded(denom*F(1e-8)))
        accepted=accepted and diff<=limit;errors.append(diff/denom if denom else F(0))
    return accepted,float(max(errors))
def targets_for(name,case):
    text=(HELD/(name+'.stdout')).read_text()
    pots=[s.split() for s in text.splitlines() if s.startswith('AUDIT_POT ')]
    if pots:return {int(s[1]):word(float.fromhex(s[4])) for s in pots},'exact native AUDIT_POT words'
    lines=text.splitlines();idx=next(i for i,s in enumerate(lines) if s.startswith('Step Atoms PotEng'))
    mu=F(float(lines[idx+1].split()[6]));c=PRO['cases'][case]
    factor=F(1)/2 if c['units']=='metal' else F(23.060549)/2
    volts=dict(zip(c['electrode_types'],c['targets_volt']))
    source=dump(HELD/'runs'/name/'endpoint.dump',case)
    return {i:O.rounded((F(volts[r['type']])+mu)*factor) for i,r in source.items() if r['type'] in volts},'reconstructed from full-precision endpoint Uchem and fixed targets'
def force_compare(rows,refs,tags):
    differences=[F(rows[i]['force'][j])-F(refs[i]['force'][j]) for i in tags for j in range(3)]
    baseline=[F(refs[i]['force'][j]) for i in tags for j in range(3)]
    den=sum(x*x for x in baseline)
    return {'atoms':len(tags),'component_rms_difference':rms(differences),'relative_L2_difference':math.sqrt(float(sum(x*x for x in differences)/den)) if den else None,'max_component_difference':float(max(map(abs,differences))),'max_atom_vector_difference':max(math.sqrt(float(sum((F(rows[i]['force'][j])-F(refs[i]['force'][j]))**2 for j in range(3)))) for i in tags)}
def main():
    index=json.loads((ROOT/'COHORT_INDEX.json').read_text());assert len(index['names'])==23 and len(set(index['names']))==23
    source=json.loads((HELD/'RESULTS.json').read_text());byname={r['name']:r for r in source['rows']}
    records=[]
    for name in index['names']:
        d=ROOT/'runs'/name;meta=json.loads((d/'identity.json').read_text());rec=json.loads((ROOT/(name+'.json')).read_text());case=meta['case'];c=PRO['cases'][case]
        assert rec['returncode']==0 and sha(ROOT/(name+'.stdout'))==rec['stdout']['sha256'] and sha(ROOT/(name+'.stderr'))==rec['stderr']['sha256']
        assert sha(d/'fixed.data')==meta['data_sha256'] and sha(d/'input.in')==meta['input_sha256'] and sha(Path(meta['binary']))==meta['binary_sha256']
        assert 'HELDOUT_FIXED_CHARGE_READBACK_COMPLETE' in (ROOT/(name+'.stdout')).read_text()
        rows=dump(d/'endpoint.dump',case);refs=dump(ROOT/'runs'/('qual-'+case)/'endpoint.dump',case)
        assert set(rows)==set(refs)
        assert all(word(r['q'])==meta['q_words'][str(i)] and list(map(word,r['xyz']))==list(map(word,refs[i]['xyz'])) for i,r in rows.items())
        assert all(math.isfinite(x) for r in rows.values() for x in [r['q'],r['ep'],*r['force'],*r['xyz']])
        ele={i for i,r in rows.items() if r['type'] in c['electrode_types']};sol=set(rows)-ele
        assert len(ele)==c['electrode_atoms']
        ions={i for i in sol if rows[i]['type'] in [5,6]};water=sol-ions
        mutant=name.startswith('mutant-');targetname=case+'-inverse' if mutant else name
        targets,method=targets_for(targetname,case);assert set(targets)==ele
        accepted,error=gate(rows,targets)
        expected=False if mutant else byname[name]['native_accepted']
        charge_diff=[F(rows[i]['q'])-F(refs[i]['q']) for i in ele]
        volts=dict(zip(c['electrode_types'],c['targets_volt']));factor=F(1)/2 if c['units']=='metal' else F(23.060549)/2
        zero=[i for i in ele if rows[i]['q']==0]
        phi=[F(rows[i]['ep'])/F(rows[i]['q'])/factor-F(volts[rows[i]['type']]) for i in ele] if not zero else []
        # A common potential is free only in the neutrality-constrained case.
        offset=sum(phi)/len(phi) if phi and c['neutrality']=='on' else F(0)
        energy_difference=sum(F(r['ep']) for r in rows.values())-sum(F(r['ep']) for r in refs.values())
        electrodes=[]
        for typ in c['electrode_types']:
            ids={i for i in ele if rows[i]['type']==typ};q=sum(F(rows[i]['q']) for i in ids);qr=sum(F(refs[i]['q']) for i in ids)
            electrodes.append({'type':typ,'atoms':len(ids),'charge_e':float(q),'reference_charge_e':float(qr),'charge_difference_e':float(q-qr),'relative_charge_difference':float(abs(q-qr)/abs(qr)) if qr else None})
        records.append({'name':name,'case':case,'negative_control':mutant,'native_expected_acceptance':expected,'fresh_native_gate_pass':accepted,'verdict_agrees':accepted==expected,'gate_target_source':method,'max_relative_potential_error':error,
          'potential_residual_rms_volt':rms([v-offset for v in phi]) if phi else None,'potential_residual_max_abs_volt':float(max(abs(v-offset) for v in phi)) if phi else None,'common_mean_removed':c['neutrality']=='on','zero_charge_atoms':zero,
          'max_charge_deviation_e':float(max(map(abs,charge_diff))),'rms_charge_deviation_e':rms(charge_diff),'net_system_charge_e':float(sum(F(r['q']) for r in rows.values())),
          'force_unit':'eV/angstrom' if c['units']=='metal' else 'kcal/mol/angstrom','solution_force':force_compare(rows,refs,sol),'ion_force':force_compare(rows,refs,ions),'water_force':force_compare(rows,refs,water),
          'electrodes':electrodes,'energy_unit':'eV' if c['units']=='metal' else 'kcal/mol','electrostatic_energy_deviation':float(energy_difference),'endpoint_sha256':sha(d/'endpoint.dump')})
    out={'status':'HELDOUT_FRESH_FORCE_AUDIT_COMPLETE','generated_utc':now().isoformat(),'hashes':{'protocol':sha(ROOT/'protocol.json'),'analyzer':sha(Path(__file__)),'oracle':sha(ORACLE),'heldout_results':sha(HELD/'RESULTS.json'),'qualification':sha(ROOT/'QUALIFICATION.json')},
      'all_21_saved_endpoint_verdicts_agree':all(r['verdict_agrees'] for r in records if not r['negative_control']),'both_negative_controls_rejected':all(not r['fresh_native_gate_pass'] for r in records if r['negative_control']),
      'limitations':json.loads((ROOT/'protocol.json').read_text())['limitations'],'rows':records}
    with (ROOT/'RESULTS.json').open('x',encoding='utf-8') as f:json.dump(out,f,indent=2)
    print(json.dumps({k:v for k,v in out.items() if k!='rows'}))
    for r in records:print(json.dumps(r))
if __name__=='__main__':main()
