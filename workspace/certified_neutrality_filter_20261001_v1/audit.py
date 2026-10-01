"""Independent rational interval replay of every saved node and decision."""
import argparse,traceback
from common import *
from checker import check
def run(case,part):
    verify();out=HERE/f'audit-{case}-p{part}-v1';out.mkdir();start=time.monotonic();rows=[];failure=None
    source=HERE/f'evidence-{case}-p{part}-v1/terminal.json';s=read(source);need(s['status']=='COMPLETE','Known completed science')
    expected={e['id']:e for e in inputs(case,part)};seen=set()
    try:
        for item in s['records']:
            need(time.monotonic()-start<150,'Audit bound');p=HERE/item['path'];need(sha(p)==item['sha256'],'Science record identity');r=read(p);e=r['input'];key=e['id']
            need(key in expected and key not in seen and e==expected[key],'Complete frozen record');seen.add(key)
            xp=p.with_name('arrays.npz');need(sha(xp)==r['arrays_sha256'],'Trace identity')
            with np.load(xp,allow_pickle=False) as z:q=z['q'].copy();trace={n:z[n].copy() for n in z.files if n!='q'}
            need(q.tobytes()==vector(e).tobytes(),'Frozen exact vector replay')
            result=check(q,r['result'],trace)
            rows.append(dict(id=key,case=case,family=e.get('family'),q_sha256=e['q_sha256'],branch=r['result']['branch'],accepted=r['result']['accepted'],audit=result))
        need(seen==set(expected),'No missing endpoint')
    except BaseException as e:failure=dict(error=repr(e),traceback=traceback.format_exc())
    result=dict(status='PASS_RATIONAL_INTERVAL_REPLAY' if failure is None else 'FAILED_OR_PARTIAL',records=rows,failure=failure,science_sha256=sha(source),freeze_sha256=sha(HERE/'FREEZE.json'),wall_seconds=time.monotonic()-start)
    save(out/'result.json',result);print(result['status'],case,part,len(rows),flush=True);return 0 if failure is None else 2
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('case');p.add_argument('part',type=int);a=p.parse_args();raise SystemExit(run(a.case,a.part))
