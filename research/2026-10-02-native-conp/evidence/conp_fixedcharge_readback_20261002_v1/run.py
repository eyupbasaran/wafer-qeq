"""Fresh, bounded force-only runs from exact saved endpoint words."""
import argparse
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path
import shutil
import struct

ROOT=Path(__file__).resolve().parent
OLD=ROOT.parent/'conp_lammps_native_20261002_v1'
SCALE=ROOT.parent/'conp_stopping_invariance_20261002_v1'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def word(x):return struct.pack('>d',x).hex()
def number(w):return struct.unpack('>d',bytes.fromhex(w))[0]
def dump(p):
    lines=p.read_text().splitlines();assert lines[:4]==['ITEM: TIMESTEP','0','ITEM: NUMBER OF ATOMS','34']
    assert lines[8]=='ITEM: ATOMS id type q x y z c_ep fx fy fz'
    rows={int(z[0]):{'type':int(z[1]),'q':float(z[2]),'xyz':list(map(float,z[3:6])),'ep':float(z[6]),'force':list(map(float,z[7:10]))} for z in map(str.split,lines[9:])}
    assert set(rows)==set(range(1,35));return rows,lines[5:8]
def reference(case):return OLD/'static-runs'/(case+'-inverse-v1')/'endpoint.dump'
def prepare():
    assert not (ROOT/'guard.py').exists()
    shutil.copy2(SCALE/'guard.py',ROOT/'guard.py')
    binary=OLD/'preserved-builds/original-v2-manifest-corrected/lmp.exe'
    assert sha(binary)=='040e50e20a20df58a8bd8d5e1fd4fa0e8fe516833161069899901e1309a004d8'
    m={'binary':str(binary),'binary_sha256':sha(binary),'protocol_sha256':sha(ROOT/'protocol.json'),'input_sha256':sha(ROOT/'readback.in'),'scale_results_sha256':sha(SCALE/'RESULTS.json')}
    with (ROOT/'IDENTITY.json').open('x',encoding='utf-8') as f:json.dump(m,f,indent=2)
    print(json.dumps(m))
def one(name,case,words=None):
    from guard import run,now
    base=json.loads((ROOT/'IDENTITY.json').read_text());binary=Path(base['binary'])
    assert sha(binary)==base['binary_sha256'] and sha(ROOT/'protocol.json')==base['protocol_sha256'] and sha(ROOT/'readback.in')==base['input_sha256']
    parent=ROOT/'runs';parent.mkdir(exist_ok=True);assert len(list(parent.iterdir()))<30
    d=parent/name;d.mkdir()
    rows,bounds=dump(reference(case))
    if words:
        assert set(words)==set(map(str,range(1,33)))
        for tag,w in words.items():rows[int(tag)]['q']=number(w)
    text='Fixed saved charges, no solver\n\n34 atoms\n4 atom types\n\n'
    text+='\n'.join(v+' '+a+'lo '+a+'hi' for v,a in zip(bounds,'xyz'))+'\n\nMasses\n\n'+'\n'.join(f'{i} 12' for i in range(1,5))+'\n\nAtoms # full\n\n'
    text+='\n'.join(f'{i} 0 {r["type"]} {r["q"]:.17g} '+' '.join(f'{v:.17g}' for v in r['xyz']) for i,r in sorted(rows.items()))+'\n'
    (d/'fixed.data').write_text(text,encoding='utf-8');shutil.copy2(ROOT/'readback.in',d/'input.in')
    rec={'name':name,'case':case,'created_utc':now().isoformat(),'reference_sha256':sha(reference(case)),'data_sha256':sha(d/'fixed.data'),'q_words':{str(i):word(r['q']) for i,r in rows.items()},**base}
    (d/'identity.json').write_text(json.dumps(rec,indent=2),encoding='utf-8')
    run(name,[binary,'-in','input.in','-log','native.log'],120,cwd=d,extra_env={'CONP_AUDIT_SCALE_LOG2':'0','CONP_AUDIT_RAW_RMS':'0'})
    fresh,_=dump(d/'endpoint.dump')
    assert all(word(fresh[i]['q'])==word(r['q']) and list(map(word,fresh[i]['xyz']))==list(map(word,r['xyz'])) for i,r in rows.items())
    return name,fresh
def qualify():
    result=[]
    for case in ['balanced-solute','positive-solute']:
        name,rows=one('qual-'+case,case);ref,_=dump(reference(case))
        errors=[abs(F(rows[i]['ep'])-F(r['ep']))/max(F(1),abs(F(r['ep']))) for i,r in ref.items()]
        result.append({'name':name,'q_xyz_words_preserved':True,'max_scaled_energy_difference':float(max(errors)),'qualified':max(errors)<=F(1e-10)})
    out={'checks':result,'qualified':all(r['qualified'] for r in result)}
    with (ROOT/'QUALIFICATION.json').open('x',encoding='utf-8') as f:json.dump(out,f,indent=2)
    print(json.dumps(out));assert out['qualified']
def cohort():
    assert json.loads((ROOT/'QUALIFICATION.json').read_text())['qualified']
    results=json.loads((SCALE/'RESULTS.json').read_text());names=[]
    for r in results['rows']:
        names.append(one(r['name'],r['case'],r['final_q_words'])[0])
    for case in ['balanced-solute','positive-solute']:
        ref,_=dump(reference(case));words={str(i):word(r['q']) for i,r in ref.items() if i<=32};words['1']=word(number(words['1'])*2)
        names.append(one('mutant-'+case,case,words)[0])
    with (ROOT/'COHORT_INDEX.json').open('x',encoding='utf-8') as f:json.dump({'names':names},f,indent=2)
    print(json.dumps({'completed_readbacks':len(names)}))
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('action',choices=['prepare','qualify','cohort']);a=ap.parse_args()
    {'prepare':prepare,'qualify':qualify,'cohort':cohort}[a.action]()
