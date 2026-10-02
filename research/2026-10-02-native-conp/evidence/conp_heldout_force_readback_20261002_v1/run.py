"""Qualified full-precision mesh capture, then fresh fixed-charge force reads."""
import argparse
from fractions import Fraction as F
import json
from pathlib import Path
import re
import shutil
import struct
from prepare import ROOT,OLD,HELD,sha
from guard import run,now

PRO=json.loads((HELD/'protocol.json').read_text())
def word(x):return struct.pack('>d',x).hex()
def number(w):return struct.unpack('>d',bytes.fromhex(w))[0]
def dump(p,case):
    lines=p.read_text().splitlines()
    assert lines[:3]==['ITEM: TIMESTEP','0','ITEM: NUMBER OF ATOMS'] and int(lines[3])==PRO['cases'][case]['atoms']
    assert lines[8]=='ITEM: ATOMS id type q x y z c_ep fx fy fz'
    rows={int(z[0]):{'type':int(z[1]),'q':float(z[2]),'xyz':list(map(float,z[3:6])),'ep':float(z[6]),'force':list(map(float,z[7:10]))} for z in map(str.split,lines[9:])}
    assert len(rows)==PRO['cases'][case]['atoms']
    return rows
def fields(r):return tuple(map(word,[r['q'],*r['xyz'],r['ep'],*r['force']]))
def reference(case):return HELD/'runs'/(case+'-inverse')/'endpoint.dump'
def newrun(name):
    parent=ROOT/'runs';parent.mkdir(exist_ok=True);assert len(list(parent.iterdir()))<27
    d=parent/name;d.mkdir();return d
def observer():
    bd=ROOT/'binary-v1';bd.mkdir()
    shutil.copy2(ROOT/'build-v1/lammps/lmp.exe',bd/'lmp.exe')
    dll=next(ROOT.glob('libscipy_openblas-*.dll'));shutil.copy2(dll,bd/dll.name)
    identity={'binary_sha256':sha(bd/'lmp.exe'),'protocol_sha256':sha(ROOT/'protocol.json'),'source_manifest_sha256':sha(ROOT/'SOURCE_MANIFEST.json')}
    (bd/'identity.json').write_text(json.dumps(identity,indent=2),encoding='utf-8')
    cases=[]
    for case in PRO['cases']:
        name='observer-'+case;d=newrun(name)
        for n in ['input.in','data.lammpsdata']:shutil.copy2(HELD/'inputs'/case/n,d/n)
        meta={**identity,'case':case,'input_sha256':sha(d/'input.in'),'data_sha256':sha(d/'data.lammpsdata'),'reference_sha256':sha(reference(case))}
        (d/'identity.json').write_text(json.dumps(meta,indent=2),encoding='utf-8')
        run(name,[bd/'lmp.exe','-in','input.in','-log','native.log','-var','solver','inv','-var','stopping','res'],600,cwd=d)
        rows=dump(d/'endpoint.dump',case);ref=dump(reference(case),case)
        equal=set(rows)==set(ref) and all(rows[i]['type']==r['type'] and fields(rows[i])==fields(r) for i,r in ref.items())
        txt=(ROOT/(name+'.stdout')).read_text()
        g=re.findall(r'^  G vector \(1/distance\) = (\S+)$',txt,re.M)
        grid=re.findall(r'^  grid = (\d+) (\d+) (\d+)$',txt,re.M)
        order=re.findall(r'^  stencil order = (\d+)$',txt,re.M)
        assert len(g)==len(grid)==len(order)==1
        cases.append({'case':case,'qualified':equal,'all_dumped_words_equal':equal,'gewald_decimal':g[0],'gewald_word':word(float(g[0])),'grid':list(map(int,grid[0])),'order':int(order[0]),'stdout_sha256':sha(ROOT/(name+'.stdout'))})
    out={'created_utc':now().isoformat(),'qualified':all(r['qualified'] for r in cases),'cases':cases,**identity}
    with (ROOT/'OBSERVER_QUALIFICATION.json').open('x',encoding='utf-8') as f:json.dump(out,f,indent=2)
    print(json.dumps(out),flush=True)
    assert out['qualified']
def fixed_input(case,mesh):
    source=(HELD/'inputs'/case/'input.in').read_text();out=[]
    for s in source.splitlines():
        if s.startswith('set type ') or s.startswith('fix conp '):continue
        if s.startswith('read_data '):s='read_data fixed.data'
        if s.startswith('kspace_style '):s=f'kspace_style pppm {PRO["cases"][case]["kspace_accuracy"]}'
        if s.startswith('thermo_style '):s='thermo_style custom step atoms pe ecoul elong c_qtot c_epsum'
        if s.startswith('print '):s='print "HELDOUT_FIXED_CHARGE_READBACK_COMPLETE"'
        if s=='run 0':out.append('kspace_modify mesh '+' '.join(map(str,mesh['grid']))+' order '+str(mesh['order'])+' gewald '+mesh['gewald_decimal'])
        out.append(s)
    assert sum(s=='run 0' for s in out)==1 and all(not s.startswith(('fix ','shell ','run 1','minimize ')) for s in out)
    return '\n'.join(out)+'\n'
def one(name,case,charges=None):
    observer=json.loads((ROOT/'OBSERVER_QUALIFICATION.json').read_text());assert observer['qualified']
    assert sha(ROOT/'protocol.json')==observer['protocol_sha256']
    mesh=next(x for x in observer['cases'] if x['case']==case)
    original=OLD/'preserved-builds/original-v2-manifest-corrected/lmp.exe'
    assert sha(original)=='040e50e20a20df58a8bd8d5e1fd4fa0e8fe516833161069899901e1309a004d8'
    d=newrun(name);ref=dump(reference(case),case);q={i:r['q'] for i,r in ref.items()}
    tags={i for i,r in ref.items() if r['type'] in PRO['cases'][case]['electrode_types']}
    if charges is not None:
        assert set(map(int,charges))==tags
        q.update({int(i):number(w) for i,w in charges.items()})
    source=HELD/'inputs'/case/'data.lammpsdata';lines=source.read_text().splitlines()
    start=lines.index('Atoms # full')+2;seen=set()
    for j in range(start,start+len(ref)):
        z=lines[j].split();i=int(z[0]);assert i in q and i not in seen;seen.add(i)
        assert int(z[2])==ref[i]['type'];z[3]=format(q[i],'.17g');lines[j]=' '.join(z)
    assert seen==set(ref)
    (d/'fixed.data').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    (d/'input.in').write_text(fixed_input(case,mesh),encoding='utf-8')
    meta={'created_utc':now().isoformat(),'name':name,'case':case,'binary_sha256':sha(original),'binary':str(original),'protocol_sha256':observer['protocol_sha256'],'observer_qualification_sha256':sha(ROOT/'OBSERVER_QUALIFICATION.json'),'input_sha256':sha(d/'input.in'),'data_sha256':sha(d/'fixed.data'),'source_data_sha256':sha(source),'reference_sha256':sha(reference(case)),'q_words':{str(i):word(x) for i,x in q.items()},'mesh':mesh}
    (d/'identity.json').write_text(json.dumps(meta,indent=2),encoding='utf-8')
    run(name,[original,'-in','input.in','-log','native.log'],120,cwd=d)
    rows=dump(d/'endpoint.dump',case)
    assert set(rows)==set(ref) and all(word(r['q'])==word(q[i]) and list(map(word,r['xyz']))==list(map(word,ref[i]['xyz'])) for i,r in rows.items())
    return name,rows
def qualify():
    results=[]
    for case in PRO['cases']:
        name,rows=one('qual-'+case,case);ref=dump(reference(case),case)
        ep=[abs(F(r['ep'])-F(ref[i]['ep']))/max(F(1),abs(F(ref[i]['ep']))) for i,r in rows.items()]
        force=[abs(F(x)-F(y))/max(F(1),abs(F(y))) for i,r in rows.items() for x,y in zip(r['force'],ref[i]['force'])]
        results.append({'case':case,'name':name,'q_xyz_words_preserved':True,'max_scaled_energy_difference':float(max(ep)),'max_scaled_force_component_difference':float(max(force)),'qualified':max(ep)<=F(1e-10) and max(force)<=F(1e-10)})
    out={'created_utc':now().isoformat(),'cases':results,'qualified':all(x['qualified'] for x in results)}
    with (ROOT/'QUALIFICATION.json').open('x',encoding='utf-8') as f:json.dump(out,f,indent=2)
    print(json.dumps(out),flush=True);assert out['qualified']
def cohort():
    assert json.loads((ROOT/'QUALIFICATION.json').read_text())['qualified']
    source=json.loads((HELD/'RESULTS.json').read_text());selected=[r for r in source['rows'] if r['arm']=='scaled'];assert len(selected)==20
    names=[]
    for row in selected:names.append(one(row['name'],row['case'],row['final_q_words'])[0])
    case='slit2nm';r=dump(HELD/'runs'/'slit2nm-original-relb'/'endpoint.dump',case)
    charges={str(i):word(v['q']) for i,v in r.items() if v['type'] in PRO['cases'][case]['electrode_types']}
    names.append(one('slit2nm-original-relb',case,charges)[0])
    for case in PRO['cases']:
        ref=dump(reference(case),case);charges={str(i):word(r['q']) for i,r in ref.items() if r['type'] in PRO['cases'][case]['electrode_types']}
        first=min(map(int,charges));charges[str(first)]=word(number(charges[str(first)])*2)
        names.append(one('mutant-'+case,case,charges)[0])
    with (ROOT/'COHORT_INDEX.json').open('x',encoding='utf-8') as f:json.dump({'names':names,'created_utc':now().isoformat()},f,indent=2)
    print(json.dumps({'completed_readbacks':len(names)}),flush=True)
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('action',choices=['observer','qualify','cohort']);a=ap.parse_args();globals()[a.action]()
