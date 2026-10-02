"""Single-owner bounded native runs; failed endpoints retained, no retry."""
import argparse
import json
from pathlib import Path
import shutil
import struct
from prepare import ROOT,sha
def words(path):
    lines=path.read_text().splitlines();assert lines[8]=='ITEM: ATOMS id type q x y z c_ep fx fy fz'
    return {z[0]:struct.pack('>d',float(z[2])).hex() for z in map(str.split,lines[9:])}
def one(case,arm,k=0,raw=False):
    from guard import run,now
    m=json.loads((ROOT/'IDENTITY.json').read_text());assert sha(ROOT/'protocol.json')==m['protocol_sha256']
    kind='instrumented' if arm=='scaled' else ('repaired' if arm=='repaired-relb' else 'original')
    name=f'{case}-{arm}'+(f'-{"rawrms" if raw else "upstream"}-k{"m" if k<0 else "p"}{abs(k):02d}' if arm=='scaled' else '')
    parent=ROOT/'runs';parent.mkdir(exist_ok=True);assert len(list(parent.iterdir()))<32
    d=parent/name;d.mkdir()
    binary=Path(m['binaries'][kind]['path']);assert sha(binary)==m['binaries'][kind]['sha256']
    for fn in ['data.lammpsdata','input.in']:shutil.copy2(ROOT/'inputs'/case/fn,d/fn)
    assert sha(d/'input.in')==m['cases'][case]['input_sha256'] and sha(d/'data.lammpsdata')==m['cases'][case]['source_data_sha256']
    env={'CONP_AUDIT_SCALE_LOG2':str(k),'CONP_AUDIT_RAW_RMS':str(int(raw))}
    solver='inv' if arm=='inverse' else 'pcg';stopping='rel_B' if arm.endswith('relb') else 'res'
    meta={'name':name,'case':case,'arm':arm,'scale_log2':k,'raw_rms':raw,'solver':solver,'stopping':stopping,'binary':str(binary),'binary_sha256':sha(binary),'input_sha256':sha(d/'input.in'),'data_sha256':sha(d/'data.lammpsdata'),'protocol_sha256':m['protocol_sha256'],'environment':env,'created_utc':now().isoformat()}
    (d/'identity.json').write_text(json.dumps(meta,indent=2),encoding='utf-8')
    try:run(name,[binary,'-in','input.in','-log','native.log','-var','solver',solver,'-var','stopping',stopping],600 if arm=='inverse' else 300,cwd=d,extra_env=env)
    except RuntimeError:
        record=json.loads((ROOT/(name+'.json')).read_text())
        if 'guard_failure' in record or 'cleanup_incomplete' in record:raise
    return name
def qualify():
    from guard import now
    results=[]
    for case in ['slit2nm','nanochannel']:
        inv=one(case,'inverse');irec=json.loads((ROOT/(inv+'.json')).read_text())
        if irec['returncode']!=0:
            results.append({'case':case,'inverse':inv,'qualified':False,'reason':'inverse-native-rejected; no scaled cohort admitted'});continue
        original=one(case,'original-res');base=json.loads((ROOT/(original+'.json')).read_text())
        inst=one(case,'scaled');audit=json.loads((ROOT/(inst+'.json')).read_text())
        equal=base['returncode']==0 and audit['returncode']==0 and words(ROOT/'runs'/original/'endpoint.dump')==words(ROOT/'runs'/inst/'endpoint.dump')
        results.append({'case':case,'inverse':inv,'original':original,'instrumented':inst,'endpoint_words_equal':equal,'qualified':equal})
    out={'created_utc':now().isoformat(),'cases':results,'qualified':all(r['qualified'] for r in results)}
    with (ROOT/'QUALIFICATION.json').open('x',encoding='utf-8') as f:json.dump(out,f,indent=2)
    print(json.dumps(out),flush=True)
def cohort():
    from guard import now
    q=json.loads((ROOT/'QUALIFICATION_v2.json').read_text());assert q['qualified'],'Both held-out cases must qualify; do not drop a failed case'
    assert sha(ROOT/'QUALIFICATION.json')==q['prior_qualification_sha256']
    assert sha(Path(q['capture_qualification_path']))==q['capture_qualification_sha256']
    assert sha(ROOT/'ARM_ELIGIBILITY.json')==q['eligibility_amendment_sha256']
    names=[]
    for k in [-16,-8,0,8,16]:
        for case in ['slit2nm','nanochannel']:
            for raw in [False,True]:
                if k==0 and not raw:names.append(case+'-scaled-upstream-kp00');continue
                names.append(one(case,'scaled',k,raw))
    # Pinned documentation requires selfGG off for REL_B; nanochannel keeps on.
    # See prospective ARM_ELIGIBILITY.json; do not label unsupported usage a failure.
    for case in ['slit2nm']:
        for arm in ['original-relb','repaired-relb']:names.append(one(case,arm))
    with (ROOT/'COHORT_INDEX.json').open('x',encoding='utf-8') as f:json.dump({'created_utc':now().isoformat(),'names':names},f,indent=2)
    print(json.dumps({'primary_cohort':len(names)}),flush=True)
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('action',choices=['qualify','cohort']);a=ap.parse_args();{'qualify':qualify,'cohort':cohort}[a.action]()
