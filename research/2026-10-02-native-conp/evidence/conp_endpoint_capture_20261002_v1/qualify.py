import json
from pathlib import Path
import re
import shutil
import struct
from prepare import ROOT,OLD,SCALE,sha
from guard import run,now
HELD=ROOT.parent/'conp_native_heldout_20261002_v1'
def word(x):return struct.pack('>d',x).hex()
def qwords(p):return {z[0]:word(float(z[2])) for z in map(str.split,p.read_text().splitlines()[9:])}
def potentials(text,prefix):
    return {z[1]:tuple(word(float.fromhex(x)) for x in z[2:]) for z in map(str.split,text.splitlines()) if z and z[0]==prefix}
def main():
    bd=ROOT/'binary-v1';bd.mkdir();shutil.copy2(ROOT/'build-v1/lammps/lmp.exe',bd/'lmp.exe');dll=next(ROOT.glob('libscipy_openblas-*.dll'));shutil.copy2(dll,bd/dll.name)
    binary=bd/'lmp.exe';identity={'binary_sha256':sha(binary),'source_manifest_sha256':sha(ROOT/'SOURCE_MANIFEST.json'),'protocol_sha256':sha(ROOT/'protocol.json')};(bd/'identity.json').write_text(json.dumps(identity,indent=2),encoding='utf-8')
    outcomes=[]
    for case in ['balanced-solute','positive-solute','slit2nm','nanochannel']:
        name='capture-'+case;d=ROOT/'runs'/name;d.mkdir(parents=True)
        if case in ['slit2nm','nanochannel']:
            source=HELD/'runs'/(case+'-original-res');extra=['-var','solver','pcg','-var','stopping','res'];original_log=HELD/(case+'-original-res.stdout')
            for n in ['input.in','data.lammpsdata']:shutil.copy2(source/n,d/n)
        else:
            source=OLD/'static-runs'/(case+'-original-res-v1');extra=['-var','solver','pcg','-var','stopping','res','-var','qs1','1','-var','qs2','-1' if case=='balanced-solute' else '1'];original_log=OLD/(case+'-original-res-v1.stdout')
            shutil.copy2(source/'input.in',d/'input.in')
        (d/'identity.json').write_text(json.dumps({**identity,'case':case,'source_directory':str(source),'input_sha256':sha(d/'input.in'),'original_log_sha256':sha(original_log),'created_utc':now().isoformat()},indent=2),encoding='utf-8')
        try:run(name,[binary,'-in','input.in','-log','native.log',*extra],120,cwd=d)
        except RuntimeError:
            rec=json.loads((ROOT/(name+'.json')).read_text())
            if 'guard_failure' in rec or 'cleanup_incomplete' in rec:raise
        rec=json.loads((ROOT/(name+'.json')).read_text());text=(ROOT/(name+'.stdout')).read_text();pots=potentials(text,'CAPTURE_POT')
        if case!='slit2nm':
            equal=rec['returncode']==0 and qwords(d/'endpoint.dump')==qwords(source/'endpoint.dump')
            outcomes.append({'case':case,'original_endpoint_q_words_equal':equal,'qualified':equal})
        else:
            full=potentials((HELD/'slit2nm-scaled-upstream-kp00.stdout').read_text(),'AUDIT_POT')
            first=lambda t:next(s for s in t.splitlines() if 'ecoul:' in s and 'econtrol:' in s)
            rejection_equal=first(text)==first(original_log.read_text())
            equal=rec['returncode']==1 and rejection_equal and pots==full and len(pots)==616
            outcomes.append({'case':case,'native_rejection_reproduced':rec['returncode']==1,'original_first_rejection_line_equal':rejection_equal,'all_capture_vs_instrumented_words_equal':pots==full,'recorded_atoms':len(pots),'qualified':equal})
    record={'created_utc':now().isoformat(),'checks':outcomes,'qualified':all(x['qualified'] for x in outcomes),'scope':'All captured original arithmetic is unchanged. Accepted endpoint q words match; original rejected run supplies only its first rejection, whereas all 616 words are compared using the separate endpoint-only build.'}
    with (ROOT/'QUALIFICATION.json').open('x',encoding='utf-8') as f:json.dump(record,f,indent=2)
    print(json.dumps(record),flush=True)
if __name__=='__main__':main()
