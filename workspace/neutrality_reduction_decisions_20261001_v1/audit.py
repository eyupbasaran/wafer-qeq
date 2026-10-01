"""Integer replay of every fixed reduction result and exact classification."""
import argparse,traceback
from common import *
import integer_audit as ia
def run(case,part):
    freeze=verify();out=HERE/f'audit-{case}-p{part}-v1';out.mkdir();start=time.monotonic();rows=[];failure=None
    path=HERE/f'evidence-{case}-p{part}-v1/terminal.json';r=read(path);need(r['status']=='COMPLETE','Completed science before independent audit')
    try:
        expected={(case,a,s) for a in ARMS for s in steps(case,part)};seen=set()
        for row in r['records']:
            need(time.monotonic()-start<150,'Auditor bound')
            key=(case,row['arm'],row['step']);need(key in expected and key not in seen,'Complete disjoint census');seen.add(key)
            p,parent,t,idx,q=record(*key);need(idx==row['baseline_index'] and hashlib.sha256(q.tobytes()).hexdigest()==row['q_sha256'],'Independent exact input read')
            need(parent['checkpoints'][idx]==row['original_gate'],'Preserved original gate')
            bs=[int(x) for x in q.view(np.uint32)];truth=ia.oracle(bs);classifications={}
            need(list(row['policies'])==list(POLICIES),'Six policies once each')
            for policy,result in row['policies'].items():
                ia.check(bs,policy,result)
                label=('TP' if result['accepted'] else 'FN') if truth['accepted'] else ('FP' if result['accepted'] else 'TN')
                classifications[policy]=dict(label=label,invalid=result['status']=='INVALID')
            # Independent division check plus historical scalar identity, not NumPy tree replay.
            old=row['original_gate'];o=row['policies']['numpy32']
            for name,field in (('sum_bits','charge'),('l1_bits','l1'),('ratio_bits','xi')):
                b=int(np.asarray(old[field],dtype=np.float32).view(np.uint32));need(o[name]==b,'Historical reduction bit identity')
            rows.append(dict(case=case,arm=key[1],step=key[2],q_sha256=row['q_sha256'],truth=truth,classifications=classifications))
        need(seen==expected,'No missing endpoint')
    except BaseException as exc:failure=dict(error=repr(exc),traceback=traceback.format_exc())
    result=dict(status='PASS_INTEGER_REDUCTION_REPLAY' if failure is None else 'FAILED_OR_PARTIAL',records=rows,failure=failure,science_sha256=sha(path),freeze_sha256=sha(HERE/'FREEZE.json'),wall_seconds=time.monotonic()-start,opaque_numpy_tree_replayed=False)
    save(out/'result.json',result);print(result['status'],case,part,len(rows),flush=True);return 0 if failure is None else 2
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('case',choices=CASES);p.add_argument('part',type=int);a=p.parse_args();raise SystemExit(run(a.case,a.part))
