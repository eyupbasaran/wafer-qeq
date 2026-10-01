import argparse,traceback
from common import *
from checker import check
def run(part):
    verify();need(read(HERE/'science-driver-v1/result.json')['status']=='COMPLETE','Science terminal')
    out=HERE/f'audit-p{part}-v1';out.mkdir();start=time.monotonic();sources={};rows=[];failure=None
    def pin(p,h=None):
        need(time.monotonic()-start<150,'Audit bound');v=sha(p);need(h is None or h==v,'Saved evidence identity');sources[p.relative_to(ROOT).as_posix()]=v
    try:
        cap=HERE/f'capture-p{part}-v1/result.json';pin(cap);c=read(cap);need(c['passed'] and c['known_terminated'],'Known terminal worker')
        tp=HERE/f'evidence-p{part}-v1/terminal.json';pin(tp);term=read(tp);need(term['status']=='COMPLETE' and term['freeze_sha256']==sha(HERE/'FREEZE.json'),'Complete frozen worker')
        expected={r['id']:r for r in read(HERE/'INPUTS.json')['entries'] if r['shard']==part};seen=set()
        for e in term['records']:
            rp=HERE/e['path'];pin(rp,e['sha256']);r=read(rp);item=r['input'];need(item==expected[item['id']] and item['id'] not in seen,'Exact unique input provenance');seen.add(item['id'])
            ap=rp.parent/'arrays.npz';pin(ap,r['arrays_sha256'])
            with np.load(ap,allow_pickle=False) as z:q=z['q'].copy();trace={k:z[k].copy() for k in z.files if k!='q'}
            original=vector(item);need(q.dtype==original.dtype and q.shape==original.shape and q.tobytes()==original.tobytes(),'Unchanged source array')
            checked=check(q,r['result'],trace);rows.append(dict(id=item['id'],population=item['population'],case=item['case'],family=item['family'],n=item['n'],q_sha256=item['q_sha256'],branch=r['result']['branch'],accepted=r['result']['accepted'],audit=checked))
        need(seen==set(expected),'All prescribed records audited')
        for rel,h in sources.items():need(sha(ROOT/rel)==h,'Evidence unchanged')
    except BaseException as exc:failure=dict(error=repr(exc),traceback=traceback.format_exc())
    save(out/'result.json',dict(status='PASS_ALL_SELECTED_VECTORS' if failure is None else 'FAILED_OR_PARTIAL',vectors=rows,sources=sources,failure=failure,wall_seconds=time.monotonic()-start))
    print('AUDIT',part,len(rows),failure,flush=True);return 0 if failure is None else 2
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('part',type=int,choices=SHARDS);raise SystemExit(run(p.parse_args().part))
