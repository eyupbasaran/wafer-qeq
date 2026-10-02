"""Independent read-only recomputation; does not import the experiment runner."""
import datetime as dt
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import struct

R=Path(__file__).resolve().parent
W=R.parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):
    s=p.read_text().splitlines();n=int(s[3]);cols=s[8].split()[2:]
    assert cols==['id','type','q','x','y','z','c_ep','fx','fy','fz']
    rows={int(a[0]):list(map(float,a[1:])) for a in map(str.split,s[9:])}
    assert len(rows)==n
    return rows
def bits(v):return [struct.pack('>d',x).hex() for x in v]
def err(a,b):
    return max(abs(Fraction(x)-Fraction(y))/max(Fraction(1),abs(Fraction(y))) for i in a for x,y in zip(a[i][6:],b[i][6:]))
def main():
    assert sha(R/'protocol.json')=='789bb877bc3b789783f24bd2568d3d7b564d5de813817374739f8d341e4b0851'
    original=W/'conp_lammps_native_20261002_v1/preserved-builds/original-v2-manifest-corrected'
    sources=json.loads((original/'source-manifest.json').read_text())['files']
    changed=[]
    for s in sources:
        if sha(R/'integrated'/s['file'])!=s['sha256']:changed.append(s['file'])
    assert changed==['src/fix_conp_ME.cpp']
    folders=sorted((R/'runs').iterdir());assert len(folders)==7
    runs=[]
    for d in folders:
        rec=json.loads((R/(d.name+'.json')).read_text());identity=json.loads((d/'identity.json').read_text())
        assert rec['returncode']==0 and 'guard_failure' not in rec
        assert sha(Path(identity['binary']))==identity['binary_sha256'] and sha(d/'input.in')==identity['input_sha256']
        text=(d/'input.in').read_text();runlines=[x.strip() for x in text.splitlines() if x.strip().startswith('run ')]
        assert runlines==['run 0']
        for suffix in ['stdout','stderr']:assert sha(R/(d.name+'.'+suffix))==rec[suffix]['sha256']
        assert 'ERROR' not in (R/(d.name+'.stdout')).read_text()
        runs.append({'name':d.name,'binary_sha256':identity['binary_sha256'],'endpoint_sha256':sha(d/'endpoint.dump'),'returncode':0})
    pairs=[
        ('minimal',R/'runs/minimal-repaired',R/'runs/minimal-original',R/'runs/minimal-fixed-full'),
        ('slit2nm',R/'runs/repaired-slit2nm',W/'conp_native_heldout_20261002_v1/runs/slit2nm-inverse',W/'conp_heldout_force_readback_20261002_v2/runs/qual-slit2nm'),
        ('nanochannel',R/'runs/repaired-nanochannel',W/'conp_native_heldout_20261002_v1/runs/nanochannel-inverse',W/'conp_heldout_force_readback_20261002_v2/runs/qual-nanochannel'),
        ('nonbonded',R/'runs/repaired-nonbonded-control',W/'conp_lammps_native_20261002_v1/static-runs/balanced-solute-inverse-v1',W/'conp_lammps_native_20261002_v1/static-runs/balanced-solute-inverse-v1'),
    ]
    comparisons=[]
    for name,p,o,f in pairs:
        a,b,c=[read(x/'endpoint.dump') for x in [p,o,f]]
        assert a.keys()==b.keys()==c.keys()
        unchanged=all(bits(a[i][:6])==bits(b[i][:6]) for i in a)
        e=err(a,c);assert unchanged and e<=Fraction(1e-10)
        if name=='nonbonded':assert e==0
        comparisons.append({'case':name,'atoms':len(a),'charge_xyz_electrostatic_words_unchanged':unchanged,'max_scaled_force_error':float(e),'reference_hash':sha(f/'endpoint.dump')})
    # Independent finite-difference derivative of the minimal bonded energy.
    original=read(R/'runs/minimal-original/endpoint.dump');fixed=read(R/'runs/minimal-repaired/endpoint.dump')
    xyz=[original[i][2:5] for i in [33,34,35]]
    def energy(x):
        a=[x[1][j]-x[0][j] for j in range(3)];b=[x[2][j]-x[0][j] for j in range(3)]
        la=math.sqrt(sum(t*t for t in a));lb=math.sqrt(sum(t*t for t in b))
        theta=math.acos(sum(u*v for u,v in zip(a,b))/(la*lb))
        return 450*((la-.9572)**2+(lb-.9572)**2)+55*(theta-104.52*math.pi/180)**2
    fd=[]
    for h in [1e-4,1e-5]:
        errors=[]
        for i in range(3):
            for j in range(3):
                samples=[]
                for m in [-2,-1,1,2]:
                    x=[v.copy() for v in xyz];x[i][j]+=m*h;samples.append(energy(x))
                force=-(samples[0]-8*samples[1]+8*samples[2]-samples[3])/(12*h)
                observed=fixed[33+i][6+j]-original[33+i][6+j]
                errors.append(abs(force-observed))
        fd.append({'h_angstrom':h,'max_absolute_force_difference_kcal_mol_angstrom':max(errors)})
    assert all(v['max_absolute_force_difference_kcal_mol_angstrom']<1e-6 for v in fd)
    result={'utc':dt.datetime.now(dt.timezone.utc).isoformat(),'status':'PASS_WITH_STATIC_ONLY_SCOPE','changed_source_files':changed,'native_runs':runs,'comparisons':comparisons,'independent_bonded_energy_finite_differences':fd,'scientific_scope':'run-0 native setup only; no MD, SHAKE, new algorithm or speedup inference','hashes':{'audit':sha(Path(__file__)),'protocol':sha(R/'protocol.json'),'experiment_results':sha(R/'RESULTS.json')}}
    with (R/'RELEASE_AUDIT.json').open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
    print(json.dumps(result),flush=True)

if __name__=='__main__':main()
