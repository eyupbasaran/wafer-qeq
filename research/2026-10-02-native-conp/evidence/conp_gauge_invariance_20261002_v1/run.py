import datetime as dt
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import shutil
ROOT=Path(__file__).resolve().parent;W=ROOT.parent
spec=importlib.util.spec_from_file_location('bounded_guard',W/'conp_setup_force_repair_20261002_v1/guard.py');G=importlib.util.module_from_spec(spec);spec.loader.exec_module(G)
G.ROOT=ROOT;G.END=dt.datetime.fromisoformat('2026-10-02T05:30:00+00:00')
CAP=W/'conp_endpoint_capture_20261002_v1/binary-v1/lmp.exe'
PCG=W/'conp_stopping_invariance_20261002_v1/binary-v1/lmp.exe'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    assert (G.END-G.now()).total_seconds()>6360
    assert sha(CAP)=='7750d61af3d9c62872047edf789d1f63423ead946276787cf0bd7639d5a1c863'
    assert sha(PCG)=='c53c4dc2c3ffd64be0a56855f8a4510ff84d03844214073a50c6f8be2b5b3350'
    jobs=[]
    for case in ['balanced-solute','positive-solute','slit2nm','nanochannel']:
        if case in ['slit2nm','nanochannel']:
            src=W/'conp_native_heldout_20261002_v1/inputs'/case;extra=[]
            shifts=[0,-.5,.5,-10,10] if case=='slit2nm' else [0,-10,10]
        else:
            src=W/'conp_lammps_native_20261002_v1/static-runs'/(case+'-inverse-v1');extra=['-var','qs1','1','-var','qs2','-1' if case=='balanced-solute' else '1'];shifts=[0,-1,1,-10,10]
        for arm in (['inverse'] if case=='nanochannel' else ['inverse','rho','rawrms']):
            for index,shift in enumerate(shifts):
                jobs.append((case,src,extra,arm,index,shift))
    assert len(jobs)==48
    parent=ROOT/'runs';parent.mkdir();records=[]
    frozen={'protocol':sha(ROOT/'protocol.json'),'runner':sha(Path(__file__)),'guard':sha(Path(G.__file__)),'endpoint_binary':sha(CAP),'pcg_binary':sha(PCG)}
    with (ROOT/'ADMISSION.json').open('x',encoding='utf-8') as f:json.dump({'utc':G.now().isoformat(),'bound_seconds':6360,'remaining_seconds':(G.END-G.now()).total_seconds(),'hashes':frozen},f,indent=2)
    for case,src,extra,arm,index,shift in jobs:
        name=f'{case}-{arm}-s{index}';d=parent/name;d.mkdir()
        source=(src/'input.in').read_text();matches=[]
        def change(m):
            value=float(m[2]);matches.append((int(m[1]),value,value+shift));return 'metal '+m[1]+' '+format(value+shift,'.17g')
        text=re.sub(r'metal\s+(\d+)\s+(-?\d+(?:\.\d+)?)',change,source);assert len(matches)==2
        assert [s for s in text.splitlines() if s.startswith('run ')]==['run 0']
        (d/'input.in').write_text(text,encoding='utf-8')
        if (src/'data.lammpsdata').exists():shutil.copy2(src/'data.lammpsdata',d/'data.lammpsdata')
        binary=CAP if arm=='inverse' else PCG
        identity={'name':name,'case':case,'arm':arm,'shift_volt':shift,'constrained':case!='nanochannel','source':str(src),'source_input_sha256':sha(src/'input.in'),'input_sha256':sha(d/'input.in'),'changed_potentials':matches,'binary_sha256':sha(binary),'protocol_sha256':frozen['protocol']}
        with (d/'identity.json').open('x',encoding='utf-8') as f:json.dump(identity,f,indent=2)
        args=[binary,'-in','input.in','-log','native.log','-var','solver','inv' if arm=='inverse' else 'pcg','-var','stopping','res',*extra]
        try:G.run(name,args,120,cwd=d,extra_env={'CONP_AUDIT_SCALE_LOG2':'0','CONP_AUDIT_RAW_RMS':str(int(arm=='rawrms'))})
        except RuntimeError:
            receipt=json.loads((ROOT/(name+'.json')).read_text());out=(ROOT/(name+'.stdout')).read_text()
            if receipt.get('returncode')!=1 or 'guard_failure' in receipt or 'cleanup_incomplete' in receipt or 'Invalid electrostatic potential by Fix Conp/GA!' not in out:raise
        records.append(identity)
    with (ROOT/'COHORT_COMPLETE.json').open('x',encoding='utf-8') as f:json.dump({'utc':G.now().isoformat(),'count':len(records),'jobs':records,'hashes':frozen},f,indent=2)
    print('48 NATIVE STATIC ATTEMPTS TERMINAL',flush=True)
if __name__=='__main__':main()
