"""Native qualifications and prospectively registered scale/norm cohort."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import struct
from guard import ROOT,run,now

OLD=ROOT.parent/'conp_lammps_native_20261002_v1'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def label(case,k,raw):return f'{case}-{"rawrms" if raw else "upstream"}-k{"m" if k<0 else "p"}{abs(k):02d}'
def freeze():
    dest=ROOT/'binary-v1';dest.mkdir()
    src=ROOT/'build-v1/lammps/lmp.exe';shutil.copy2(src,dest/'lmp.exe')
    dll=next(ROOT.glob('libscipy_openblas-*.dll'));shutil.copy2(dll,dest/dll.name)
    rec=dict(created_utc=now().isoformat(),binary_sha256=sha(src),dll_sha256=sha(dll),source_manifest_sha256=sha(ROOT/'SOURCE_MANIFEST.json'),protocol_sha256=sha(ROOT/'protocol.json'))
    (dest/'identity.json').write_text(json.dumps(rec,indent=2),encoding='utf-8');print(json.dumps(rec),flush=True)
def one(case,k,raw):
    assert case in ['balanced-solute','positive-solute'] and k in [-16,-8,0,8,16]
    binary=ROOT/'binary-v1/lmp.exe'
    assert sha(binary)==json.loads((ROOT/'binary-v1/identity.json').read_text())['binary_sha256']
    name=label(case,k,raw);d=ROOT/'runs'/name;d.parent.mkdir(exist_ok=True)
    assert len(list(d.parent.iterdir()))<36
    d.mkdir();shutil.copy2(ROOT/'static_case_v2.in',d/'input.in')
    charge2=-1 if case=='balanced-solute' else 1
    env={'CONP_AUDIT_SCALE_LOG2':str(k),'CONP_AUDIT_RAW_RMS':str(int(raw))}
    rec=dict(created_utc=now().isoformat(),name=name,case=case,scale_log2=k,raw_rms=raw,binary_sha256=sha(binary),input_sha256=sha(d/'input.in'),protocol_sha256=sha(ROOT/'protocol.json'),environment=env)
    (d/'identity.json').write_text(json.dumps(rec,indent=2),encoding='utf-8')
    args=[binary,'-in','input.in','-log','native.log','-var','solver','pcg','-var','stopping','res','-var','qs1','1','-var','qs2',str(charge2)]
    try:run(name,args,120,cwd=d,extra_env=env)
    except RuntimeError:
        result=json.loads((ROOT/(name+'.json')).read_text())
        if 'guard_failure' in result or 'cleanup_incomplete' in result:raise
    return name
def qualify():
    baseline=json.loads((OLD/'original_cohort_audit.json').read_text())['results']
    checks=[]
    for case in ['balanced-solute','positive-solute']:
        name=one(case,0,False)
        rec=json.loads((ROOT/(name+'.json')).read_text());assert rec['returncode']==0
        lines=(ROOT/'runs'/name/'endpoint.dump').read_text().splitlines()[9:]
        words={z[0]:struct.pack('>d',float(z[2])).hex() for z in map(str.split,lines)}
        ref=next(r for r in baseline if r['name']==case+'-original-res-v1')
        equal=words==ref['q_words']
        checks.append({'case':case,'name':name,'matches_original_res_q_words':equal,'native_exit_matches':ref['returncode']==rec['returncode']})
    out={'generated_utc':now().isoformat(),'checks':checks,'qualified':all(x['matches_original_res_q_words'] and x['native_exit_matches'] for x in checks)}
    with (ROOT/'QUALIFICATION.json').open('x',encoding='utf-8') as f:json.dump(out,f,indent=2)
    print(json.dumps(out),flush=True)
    assert out['qualified'],'Instrumentation equivalence failed; scaled cohort NOT admitted'
def cohort():
    assert json.loads((ROOT/'QUALIFICATION.json').read_text())['qualified']
    # Deterministic interleaving, no elapsed-time benchmark or post-hoc scale selection.
    names=[]
    for k in [-16,-8,0,8,16]:
        for case in ['balanced-solute','positive-solute']:
            for raw in [False,True]:
                if k==0 and not raw:names.append(label(case,k,raw));continue
                names.append(one(case,k,raw))
    with (ROOT/'COHORT_INDEX.json').open('x',encoding='utf-8') as f:json.dump({'names':names,'completed_utc':now().isoformat()},f,indent=2)
    print(json.dumps({'native_runs_in_primary_cohort':len(names)}),flush=True)
def main():
    ap=argparse.ArgumentParser();ap.add_argument('action',choices=['freeze','qualify','cohort']);a=ap.parse_args()
    {'freeze':freeze,'qualify':qualify,'cohort':cohort}[a.action]()
if __name__=='__main__':main()
