import datetime as dt
import difflib
import hashlib
import json
from pathlib import Path
import shutil
ROOT=Path(__file__).resolve().parent
OLD=ROOT.parent/'conp_lammps_native_20261002_v1'
HELD=ROOT.parent/'conp_native_heldout_20261002_v1'
SCALE=ROOT.parent/'conp_stopping_invariance_20261002_v1'
READBACK=ROOT.parent/'conp_heldout_force_readback_20261002_v2'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def minimal():
    pro=json.loads((ROOT/'protocol.json').read_text())['minimal_fixture']
    reference=OLD/'static-runs/balanced-solute-inverse-v1/endpoint.dump'
    lines=reference.read_text().splitlines();assert int(lines[3])==34
    rows=[s.split() for s in lines[9:]];electrodes=[z for z in rows if int(z[0])<=32];assert len(electrodes)==32
    data='Mechanistic run-0 bonded-force regression; not MD\n\n35 atoms\n4 atom types\n2 bonds\n1 bond types\n1 angles\n1 angle types\n\n'
    data+='\n'.join(s+' '+a+'lo '+a+'hi' for s,a in zip(lines[5:8],'xyz'))+'\n\nAtoms # full\n\n'
    data+='\n'.join(f'{z[0]} 0 {z[1]} '+('-2' if z[1]=='1' else '2')+' '+' '.join(z[3:6]) for z in electrodes)+'\n'
    for i,(xyz,q) in enumerate(zip(pro['molecule_positions_angstrom'],pro['molecule_charges_e']),33):data+=f'{i} 1 {3 if i==33 else 4} {q:.17g} '+' '.join(format(x,'.17g') for x in xyz)+'\n'
    data+='\nBonds\n\n1 1 33 34\n2 1 33 35\n\nAngles\n\n1 1 34 33 35\n'
    d=ROOT/'inputs/minimal';d.mkdir(parents=True);(d/'data.lammpsdata').write_text(data,encoding='utf-8')
    text='''units real
atom_style full
boundary p p p
newton on
bond_style harmonic
angle_style harmonic
read_data data.lammpsdata
mass 1 12
mass 2 12
mass 3 15.9994
mass 4 1.008
atom_modify sort 0 0
pair_style lj/cut/point/long 10 10 point 1 2.93295072600296 point 2 2.93295072600296
pair_coeff * * 0 0
pair_modify mix geometric tail no
bond_coeff 1 450 0.9572
angle_coeff 1 55 104.52
neighbor 2 bin
neigh_modify every 1 delay 0 check yes
group ELE type 1 2
kspace_style pppm_conp/ME 1e-8 sv_SOL off fixed on
kspace_modify mesh 16 16 32 gewald 0.225777
compute ep all pe/atom/ME coul kspace
compute epsum all reduce sum c_ep
compute cq all property/atom q
compute qtot all reduce sum c_cq
fix conp ELE conp/ME 1 inv metal 1 -1 metal 2 1 tol 1e-8 tol_style res max 100 printf_me -1 matrix inverse.binmat save symmetry off neutrality on pair on units eV first off check_first 0 1e-8 check on debug 0 selfGG off pcg_mat normal pshift_scale 0 Uchem_extract off
thermo 1
thermo_style custom step atoms pe ecoul elong c_qtot f_conp f_conp[1] c_epsum
thermo_modify format float %.17g
run 0
write_dump all custom endpoint.dump id type q x y z c_ep fx fy fz modify sort id format float %.17g
print "MINIMAL_BONDED_ENDPOINT_WRITTEN"
'''
    (d/'input.in').write_text(text,encoding='utf-8')
    return {'electrode_source_sha256':sha(reference),'input_sha256':sha(d/'input.in'),'data_sha256':sha(d/'data.lammpsdata')}
def main():
    pro=json.loads((ROOT/'protocol.json').read_text());now=dt.datetime.now(dt.timezone.utc)
    assert (dt.datetime.fromisoformat(pro['stage_deadline_utc'].replace('Z','+00:00'))-now).total_seconds()>pro['bounds']['whole_admission_seconds']
    assert json.loads((READBACK/'QUALIFICATION.json').read_text())['qualified']
    shutil.copytree(OLD/'integrated',ROOT/'integrated');saved=OLD/'preserved-builds/original-v2-manifest-corrected'
    for p in (saved/'changed-sources').rglob('*'):
        if p.is_file():shutil.copy2(p,ROOT/'integrated'/p.relative_to(saved/'changed-sources'))
    manifest=json.loads((saved/'source-manifest.json').read_text())
    for r in manifest['files']:assert sha(ROOT/'integrated'/r['file'])==r['sha256']
    p=ROOT/'integrated/src/fix_conp_ME.cpp';before=p.read_text()
    include='#include "atom.h"\n';headers='#include "bond.h"\n#include "angle.h"\n#include "dihedral.h"\n#include "improper.h"\n'
    anchor='''  force_clear();
  electro->calc_qsqsum();
  force->pair->compute(3, 0);
  electro->compute(3, 0);'''
    assert before.count(anchor)==1 and before.count(include)==1
    bonded='''  if (atom->molecular != Atom::ATOMIC) {
    if (force->bond) force->bond->compute(3, 0);
    if (force->angle) force->angle->compute(3, 0);
    if (force->dihedral) force->dihedral->compute(3, 0);
    if (force->improper) force->improper->compute(3, 0);
  }
'''
    after=before.replace(include,include+headers).replace(anchor,anchor.replace('  electro->compute(3, 0);',bonded+'  electro->compute(3, 0);'))
    assert after.replace(headers,'',1).replace(bonded,'',1)==before
    p.write_text(after,encoding='utf-8');(ROOT/'setup-force-only.patch').write_text(''.join(difflib.unified_diff(before.splitlines(True),after.splitlines(True),fromfile='original/fix_conp_ME.cpp',tofile='force-repaired/fix_conp_ME.cpp')),encoding='utf-8')
    for n in ['CMakeLists.txt','zig-cxx.cmd','zig-cc.cmd','zig-ar.cmd','zig-ranlib.cmd','blas-import.lib','blas.def','build.py']:shutil.copy2(SCALE/n,ROOT/n)
    shutil.copy2(HELD/'guard.py',ROOT/'guard.py');dll=next(SCALE.glob('libscipy_openblas-*.dll'));shutil.copy2(dll,ROOT/dll.name)
    out={'created_utc':now.isoformat(),'protocol_sha256':sha(ROOT/'protocol.json'),'original_manifest_sha256':sha(saved/'source-manifest.json'),'modified_source_sha256':sha(p),'patch_sha256':sha(ROOT/'setup-force-only.patch'),'all_other_sources_verified':True,'qualification_sha256':sha(READBACK/'QUALIFICATION.json'),'minimal_fixture':minimal(),'whole_admission_seconds':pro['bounds']['whole_admission_seconds']}
    with (ROOT/'SOURCE_MANIFEST.json').open('x',encoding='utf-8') as f:json.dump(out,f,indent=2)
    print(json.dumps(out))
if __name__=='__main__':main()
