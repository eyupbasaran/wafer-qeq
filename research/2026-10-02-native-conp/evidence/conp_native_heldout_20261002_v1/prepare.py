"""Whitelist source force-field records; never execute the upstream MD scripts."""
from collections import Counter
import datetime as dt
import hashlib
import json
from pathlib import Path
import shutil

ROOT=Path(__file__).resolve().parent
UP=ROOT.parent/'conp_neutrality_feasibility_20261002_v1/upstream'
SCALE=ROOT.parent/'conp_stopping_invariance_20261002_v1'
OLD=ROOT.parent/'conp_lammps_native_20261002_v1'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    protocol=json.loads((ROOT/'protocol.json').read_text());end=dt.datetime.fromisoformat(protocol['stage_deadline_utc'].replace('Z','+00:00'))
    assert (end-dt.datetime.now(dt.timezone.utc)).total_seconds()>9900,'Whole primary worst-case bound no longer fits'
    assert not (ROOT/'guard.py').exists()
    guard=(SCALE/'guard.py').read_text();assert guard.count('2026-10-02T04:00:00+00:00')==1
    (ROOT/'guard.py').write_text(guard.replace('2026-10-02T04:00:00+00:00','2026-10-02T05:00:00+00:00'),encoding='utf-8')
    source_manifest=json.loads((UP.parent/'SOURCES.json').read_text())['files'];verified={r['path']:r['sha256'] for r in source_manifest}
    records={}
    for case,c in protocol['cases'].items():
        d=ROOT/'inputs'/case;d.mkdir(parents=True)
        origin=UP/c['source_directory'];data=origin/c['data_file'];script=origin/c['source_input']
        assert sha(data)==verified[c['source_directory']+'/'+c['data_file']] and sha(script)==verified[c['source_directory']+'/'+c['source_input']]
        shutil.copy2(data,d/'data.lammpsdata')
        lines=data.read_text().splitlines();start=lines.index('Atoms # full')+2;atomlines=[]
        for s in lines[start:]:
            if not s.strip():break
            atomlines.append(s.split())
        assert len(atomlines)==c['atoms'];assert len({int(z[0]) for z in atomlines})==c['atoms']
        counts=Counter(int(z[2]) for z in atomlines);assert sum(counts[t] for t in c['electrode_types'])==c['electrode_atoms']
        records[case]={'source_data_sha256':sha(data),'source_input_sha256':sha(script),'type_counts':dict(counts),'electrode_tags':sorted(int(z[0]) for z in atomlines if int(z[2]) in c['electrode_types'])}
        allowed=['mass','pair_coeff','bond_coeff','angle_coeff']
        force=[s.split('#')[0].strip() for s in script.read_text().splitlines() if s.split() and s.split()[0] in allowed]
        assert Counter(s.split()[0] for s in force)=={'mass':6,'pair_coeff':21,'bond_coeff':1,'angle_coeff':1}
        t1,t2=c['electrode_types'];eta='2.915745790482500' if case=='slit2nm' else '2.934'
        paircut='10.0 8.0' if case=='slit2nm' else '10 10'
        intro=f'\nunits {c["units"]}\natom_style full\nboundary {c["boundary"]}\nnewton on\nbond_style harmonic\nangle_style harmonic\nread_data data.lammpsdata\natom_modify sort 0 0\npair_style lj/cut/point/long {paircut} point {t1} {eta} point {t2} {eta}\n'
        text='# Static, whitelisted adaptation; no MD or upstream shell statements.\n'+intro+'\n'.join(force)+'\n'
        text+='neighbor 2 bin\nneigh_modify every 1 delay 0 check yes\n'
        if case=='slit2nm':
            text+='set type 1 charge -0.834\nset type 2 charge 0.417\nset type 3 charge -0.009308\nset type 4 charge 0.009308\nset type 5 charge 1\nset type 6 charge -1\n'
        else:
            text+='set type 1 charge 0.001\nset type 2 charge -0.001\nset type 3 charge -0.834\nset type 4 charge 0.417\nset type 5 charge -1\nset type 6 charge 1\n'
        text+=f'group ELE type {t1} {t2}\nkspace_style pppm_conp/ME {c["kspace_accuracy"]} sv_SOL off fixed on\n'
        if 'slab' in c:text+=f'kspace_modify slab {c["slab"]}\n'
        text+='compute ep all pe/atom/ME coul kspace\ncompute epsum all reduce sum c_ep\ncompute cq all property/atom q\ncompute qtot all reduce sum c_cq\n'
        v1,v2=c['targets_volt']
        text+=f'fix conp ELE conp/ME 1 ${{solver}} metal {t1} {v1} metal {t2} {v2} tol 1e-8 tol_style ${{stopping}} max 100 printf_me -1 matrix inverse.binmat save symmetry off neutrality {c["neutrality"]} pair on units eV first off check_first 0 1e-8 check on debug 0 selfGG {c["selfGG"]} pcg_mat normal pshift_scale 0 Uchem_extract off\n'
        text+='thermo 1\nthermo_style custom step atoms pe ecoul elong c_qtot f_conp f_conp[1] c_epsum\nthermo_modify format float %.17g\nrun 0\nwrite_dump all custom endpoint.dump id type q x y z c_ep fx fy fz modify sort id format float %.17g\nprint "HELDOUT_NATIVE_ENDPOINT_WRITTEN"\n'
        assert all(not s.startswith(('shell ','fix 1 ','replicate ')) for s in text.splitlines())
        (d/'input.in').write_text(text,encoding='utf-8');records[case]['input_sha256']=sha(d/'input.in')
    binaries={
      'original':OLD/'preserved-builds/original-v2-manifest-corrected/lmp.exe',
      'repaired':OLD/'preserved-builds/repaired-expression-v1/lmp.exe',
      'instrumented':SCALE/'binary-v1/lmp.exe'}
    expected={'original':'040e50e20a20df58a8bd8d5e1fd4fa0e8fe516833161069899901e1309a004d8','repaired':'c0339cc44b8565fed6cf39e7e8df359fd0a3c0b7db2d1774c5241208f14eb0dd','instrumented':'c53c4dc2c3ffd64be0a56855f8a4510ff84d03844214073a50c6f8be2b5b3350'}
    for name,p in binaries.items():assert sha(p)==expected[name]
    out={'created_utc':dt.datetime.now(dt.timezone.utc).isoformat(),'protocol_sha256':sha(ROOT/'protocol.json'),'cases':records,'binaries':{n:{'path':str(p),'sha256':sha(p)} for n,p in binaries.items()},'whole_primary_bound_admitted_seconds':9900}
    with (ROOT/'IDENTITY.json').open('x',encoding='utf-8') as f:json.dump(out,f,indent=2)
    print(json.dumps(out))
if __name__=='__main__':main()
