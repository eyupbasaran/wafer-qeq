import datetime as dt
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('build_control',ROOT/'build.py');B=importlib.util.module_from_spec(spec);spec.loader.exec_module(B)

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    variant=sys.argv[1];assert variant in ['original','repaired']
    source=ROOT/('source-pristine' if variant=='original' else 'source-repaired')
    library=ROOT/('build-'+variant)/'libOpenMM_static.a'
    if not library.exists():
        candidates=list((ROOT/('build-'+variant)).glob('*OpenMM_static*'))
        assert len(candidates)==1,candidates
        library=candidates[0]
    binary=ROOT/('static-'+variant+'.exe')
    zig=ROOT.parent/'conp_native_reproduction_20261002_v1/toolchain/zig-x86_64-windows-0.16.0/zig.exe'
    args=[zig,'c++','-O2','-DNDEBUG','-fno-fast-math','-ffp-contract=off','-std=c++11','-DOPENMM_USE_STATIC_LIBRARIES',
          '-I'+str(source/'openmmapi/include'),'-I'+str(source/'olla/include'),'-I'+str(source/'include'),
          ROOT/'static_driver.cpp',library,'-pthread','-o',binary]
    B.G.run('driver-compile-'+variant,args,180,cwd=ROOT)
    if variant=='original':
        rows=[];identities=[]
        probe=ROOT.parent/'openmm_cg_exit_probe_20261002_v1'
        pro=json.loads((probe/'protocol.json').read_text())
        for i,d in enumerate(pro['grid']['separation_nm']):
            for j,u in enumerate(pro['grid']['half_potential_kj_mol_e']):
                for method in pro['grid']['solvers']:
                    name=f'd{i}-u{j}-{method}';rows.append(f'{name} pair {method} {d:.17g} {u:.17g} 0 0 1')
                    p=probe/'runs'/name/'endpoint.json';identities.append({'name':name,'source':str(p.relative_to(ROOT.parent)),'sha256':sha(p)})
        old=ROOT.parent/'openmm_static_control_20261002_v1'
        for p in sorted((old/'runs').glob('*/endpoint.json')):
            r=json.loads(p.read_text());name=r['name']
            rows.append(f"{name} control {r['method']} 0 0 {int(r['charged_solute'])} {r['gauge_volt']} {r['polarity']}")
            identities.append({'name':name,'source':str(p.relative_to(ROOT.parent)),'sha256':sha(p)})
        assert len(rows)==132
        with (ROOT/'cohort.txt').open('x',encoding='ascii',newline='\n') as f:f.write('\n'.join(rows)+'\n')
        with (ROOT/'DRIVER_ADMISSION.json').open('x',encoding='utf-8') as f:json.dump({'utc':dt.datetime.now(dt.timezone.utc).isoformat(),'source':sha(ROOT/'static_driver.cpp'),'cohort':sha(ROOT/'cohort.txt'),'endpoints':identities},f,indent=2)
    else:
        assert json.loads((ROOT/'ORIGINAL_QUALIFICATION.json').read_text())['qualified']
    B.G.run('native-'+variant,[binary,ROOT/'cohort.txt'],600,cwd=ROOT)

if __name__=='__main__':main()
