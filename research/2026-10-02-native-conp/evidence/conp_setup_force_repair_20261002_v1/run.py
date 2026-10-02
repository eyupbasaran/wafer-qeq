"""Seven pre-registered static native tests of the isolated setup-force repair."""
from fractions import Fraction as F
import importlib.util
import json
from pathlib import Path
import shutil
import struct
from prepare import ROOT,OLD,HELD,READBACK,sha
from guard import run,now

ORIGINAL=OLD/'preserved-builds/original-v2-manifest-corrected/lmp.exe'
def word(x):return struct.pack('>d',float(x)).hex()
def dump(p):
    lines=p.read_text().splitlines();assert lines[:3]==['ITEM: TIMESTEP','0','ITEM: NUMBER OF ATOMS'] and lines[8]=='ITEM: ATOMS id type q x y z c_ep fx fy fz'
    rows={int(z[0]):{'type':int(z[1]),'q':float(z[2]),'xyz':list(map(float,z[3:6])),'ep':float(z[6]),'force':list(map(float,z[7:10]))} for z in map(str.split,lines[9:])};assert len(rows)==int(lines[3]);return rows
def once(name,source,binary,extra=None,input_text=None,data_text=None,seconds=600):
    parent=ROOT/'runs';parent.mkdir(exist_ok=True);assert len(list(parent.iterdir()))<7
    d=parent/name;d.mkdir()
    if input_text is None:shutil.copy2(source/'input.in',d/'input.in')
    else:(d/'input.in').write_text(input_text,encoding='utf-8')
    if data_text is not None:(d/'data.lammpsdata').write_text(data_text,encoding='utf-8')
    elif (source/'data.lammpsdata').exists():shutil.copy2(source/'data.lammpsdata',d/'data.lammpsdata')
    m={'created_utc':now().isoformat(),'name':name,'binary':str(binary),'binary_sha256':sha(binary),'input_sha256':sha(d/'input.in'),'data_sha256':sha(d/'data.lammpsdata') if (d/'data.lammpsdata').exists() else None,'protocol_sha256':sha(ROOT/'protocol.json')}
    (d/'identity.json').write_text(json.dumps(m,indent=2),encoding='utf-8')
    run(name,[binary,'-in','input.in','-log','native.log',*(extra or [])],seconds,cwd=d)
    return dump(d/'endpoint.dump')
def same_numerics(a,b):
    return set(a)==set(b) and all(a[i]['type']==r['type'] and list(map(word,[a[i]['q'],*a[i]['xyz'],a[i]['ep']]))==list(map(word,[r['q'],*r['xyz'],r['ep']])) for i,r in b.items())
def force_error(a,b):
    return max(abs(F(x)-F(y))/max(F(1),abs(F(y))) for i,r in a.items() for x,y in zip(r['force'],b[i]['force']))
def main():
    assert sha(ORIGINAL)=='040e50e20a20df58a8bd8d5e1fd4fa0e8fe516833161069899901e1309a004d8'
    bd=ROOT/'binary-v1';bd.mkdir();shutil.copy2(ROOT/'build-v1/lammps/lmp.exe',bd/'lmp.exe');dll=next(ROOT.glob('libscipy_openblas-*.dll'));shutil.copy2(dll,bd/dll.name)
    patched=bd/'lmp.exe';m={'binary_sha256':sha(patched),'source_manifest_sha256':sha(ROOT/'SOURCE_MANIFEST.json'),'protocol_sha256':sha(ROOT/'protocol.json')};(bd/'identity.json').write_text(json.dumps(m,indent=2),encoding='utf-8')
    source=ROOT/'inputs/minimal';original=once('minimal-original',source,ORIGINAL);repaired=once('minimal-repaired',source,patched)
    text=(source/'input.in').read_text();lines=text.splitlines();fixed=[]
    for s in lines:
        if s.startswith('fix conp '):continue
        if s.startswith('kspace_style '):s='kspace_style pppm 1e-8'
        if s.startswith('thermo_style '):s='thermo_style custom step atoms pe ecoul elong c_qtot c_epsum'
        fixed.append(s)
    fixed='\n'.join(fixed)+'\n'
    data=(source/'data.lammpsdata').read_text().splitlines();start=data.index('Atoms # full')+2
    for i in range(start,start+35):
        z=data[i].split();z[3]=format(original[int(z[0])]['q'],'.17g');data[i]=' '.join(z)
    data='\n'.join(data)+'\n'
    full=once('minimal-fixed-full',source,ORIGINAL,input_text=fixed,data_text=data,seconds=120)
    component=fixed.replace('bond_coeff 1 450 0.9572','bond_coeff 1 0 0.9572').replace('angle_coeff 1 55 104.52','angle_coeff 1 0 104.52')
    nonbond=once('minimal-fixed-nonbonded',source,ORIGINAL,input_text=component,data_text=data,seconds=120)
    oracle=READBACK/'bonded_oracle.py';spec=importlib.util.spec_from_file_location('independent_bonded_oracle',oracle);B=importlib.util.module_from_spec(spec);spec.loader.exec_module(B)
    bf,counts=B.forces(source/'data.lammpsdata',source/'input.in',full,'p p p')
    berror=max(abs(F(full[i]['force'][j])-F(nonbond[i]['force'][j])-F(bf[i][j]))/max(F(1),abs(F(full[i]['force'][j])),abs(F(bf[i][j]))) for i in full for j in range(3))
    row={'case':'minimal','same_charge_xyz_electrostatic_energy_words':same_numerics(repaired,original),'repaired_full_force_error':float(force_error(repaired,full)),'original_nonbonded_force_error':float(force_error(original,nonbond)),'bonded_recomposition_error':float(berror),'max_original_full_force_difference':max(abs(x-y) for i,r in original.items() for x,y in zip(r['force'],full[i]['force'])),**counts}
    row['passed']=row['same_charge_xyz_electrostatic_energy_words'] and force_error(repaired,full)<=F(1e-10) and force_error(original,nonbond)<=F(1e-10) and berror<=F(1e-10)
    results=[row]
    for case in ['slit2nm','nanochannel']:
        new=once('repaired-'+case,HELD/'inputs'/case,patched,['-var','solver','inv','-var','stopping','res'])
        ref=dump(HELD/'runs'/(case+'-inverse')/'endpoint.dump');fullref=dump(READBACK/'runs'/('qual-'+case)/'endpoint.dump')
        same=same_numerics(new,ref);err=force_error(new,fullref)
        results.append({'case':case,'same_charge_xyz_electrostatic_energy_words':same,'repaired_full_force_error':float(err),'passed':same and err<=F(1e-10)})
    case='balanced-solute';source=OLD/'static-runs'/(case+'-inverse-v1')
    new=once('repaired-nonbonded-control',source,patched,['-var','solver','inv','-var','stopping','res','-var','qs1','1','-var','qs2','-1'])
    ref=dump(source/'endpoint.dump');same=same_numerics(new,ref);err=force_error(new,ref)
    results.append({'case':'nonbonded-control','same_charge_xyz_electrostatic_energy_words':same,'force_error':float(err),'all_force_words_equal':all(list(map(word,r['force']))==list(map(word,ref[i]['force'])) for i,r in new.items()),'passed':same and err==0})
    result={'created_utc':now().isoformat(),'status':'STATIC_SETUP_FORCE_REPAIR_AUDIT','all_passed':all(r['passed'] for r in results),'cases':results,'hashes':{**m,'runner':sha(Path(__file__)),'bonded_oracle':sha(oracle)},'limitations':json.loads((ROOT/'protocol.json').read_text())['limitations']}
    with (ROOT/'RESULTS.json').open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
    print(json.dumps(result),flush=True)
if __name__=='__main__':main()
