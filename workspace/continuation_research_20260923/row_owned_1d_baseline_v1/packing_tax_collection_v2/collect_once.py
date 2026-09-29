"""Explicit second read-only collection; never relaunches or acknowledges the SDK job."""
import argparse,ast,hashlib,importlib.util,json,sys,types
from pathlib import Path
HERE=Path(__file__).resolve().parent
CONTROL=HERE.parent/'packing_tax_runtime_control_v1'
PINS={'lifecycle.py':'213cfed540446e66cac0d5eae9d66e3cf70548a84d0c7a32391d500fd8bb55cc',
      'launch_once.py':'9d15faafbfa96a57764bb438922ae8eeb19604f4682c49033b79c3b422fada2a',
      'collector.py':'01e9ec97adf7846aed9ba5ac029a35cbcae346f85ad9d27f6f78ddd8cfe273b9',
      'retrieval-v1/result.json':'e9bb18fc41030810277de151ef1a07a617d38d5e38cdc5665d1c817b18bf186e'}
def need(ok,label):
    if not ok:raise ValueError(label)
def read(path):
    p=Path(path);need(p.is_file() and not p.is_symlink() and p.stat().st_size<1024*1024,'Bounded regular helper/evidence')
    return p.read_bytes()
def sha(raw):return hashlib.sha256(raw).hexdigest()
def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
def verify():
    for n,h in PINS.items():need(sha(read(CONTROL/n))==h,'Preserved helper/failure '+n)
    failure=json.loads(read(CONTROL/'retrieval-v1/result.json'));intent=json.loads(read(CONTROL/'retrieval-v1/intent.json'))
    need(failure['status']=='FAIL_READ_ONLY_COLLECTION' and failure['returncode']==1 and failure['ssh_known_terminated'] is True
        and failure['ssh_processes_requested']==1 and failure['automatic_retry'] is False and failure['remote_writes']==0,'Exact read-only collection failure, not SDK failure')
    need(intent['read_only'] is True and intent['progress_only'] is False and intent['wait_seconds']==20,'Original finite receipt wait')
    need('ValueError: No closed complete receipt within read-only wait' in read(CONTROL/'retrieval-v1/stderr.txt').decode(),'Only no-receipt-yet outcome')
    l=load(CONTROL/'launch_once.py','packing_collection_v2_launcher');l.prior();l.payload()
    return l,load(CONTROL/'collector.py','packing_collection_v2_collector')
def collection_source():
    raw=read(CONTROL/'lifecycle.py');need(sha(raw)==PINS['lifecycle.py'],'Pinned collector lifecycle')
    s=raw.decode();fn=ast.get_source_segment(s,next(n for n in ast.parse(s).body if isinstance(n,ast.FunctionDef) and n.name=='collect'))
    anchor="else:capture=l.HERE/'retrieval-v1'";need(fn.count(anchor)==1,'One capture leaf only')
    return fn.replace(anchor,"else:capture=l.HERE/'retrieval-v2'",1)
def runtime_collector(c,include_complete_stderr=False):
    if not include_complete_stderr:return c
    def query(*args,**kwargs):
        source=c.query(*args,**kwargs);a="for line in stderr.pop('complete_lines'):";need(source.count(a)==1,'One bounded stderr filter')
        # Retain the existing bounded/newline-complete record, not a second remote read.
        return source.replace(a,"for line in stderr['complete_lines']:",1)
    return types.SimpleNamespace(query=query,parse=c.parse)
def collect(l,c,wait,progress=False):
    need(type(wait) is int and 0<=wait<=60,'Explicit bounded read-only wait <=60s')
    need(not progress or wait==0,'Progress is one immediate snapshot')
    if not progress:
        need(not (l.HERE/'retrieval-v2').exists(),'One fresh manual retrieval-v2; no overwrite/retry')
        need(all(not (l.HERE/'runtime-v1'/n).exists() for n in ('evidence.tar.gz','retrieved','result.json')),'No prior complete or partial delivery to overwrite')
    # The inherited function includes its exact return verifier and launch-intent join.
    scope=dict(Path=Path,json=json,base64=__import__('base64'),subprocess=__import__('subprocess'),time=__import__('time'),
        collector=runtime_collector(c,progress))
    raw=read(CONTROL/'lifecycle.py').decode();tree=ast.parse(raw)
    expected=ast.get_source_segment(raw,next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='expected_launch_intent'))
    exec(compile(expected+'\n'+collection_source(),'pinned-read-only-retrieval-v2','exec'),scope)
    return scope['collect'](l,wait,progress)
def main():
    a=argparse.ArgumentParser(description=__doc__);m=a.add_mutually_exclusive_group(required=True)
    m.add_argument('--review',action='store_true');m.add_argument('--collect-read-only',action='store_true');m.add_argument('--progress-read-only',action='store_true')
    a.add_argument('--wait-seconds',type=int,default=0);args=a.parse_args();l,c=verify()
    if args.review:
        print(json.dumps(dict(status='PASS_LOCAL_MANUAL_READ_ONLY_COLLECTION_REVIEW',control=str(CONTROL),preserved_failure=PINS['retrieval-v1/result.json'],
            collection_source_sha256=sha(collection_source().encode()),new_receipt_capture='retrieval-v2',SDK_sessions_requested=0,network_connections=0,
            automatic_retry=False,remote_writes=0,acknowledge_guard=False,operation_failure_inferred=False),indent=2));return 0
    return collect(l,c,args.wait_seconds,args.progress_read_only)
if __name__=='__main__':raise SystemExit(main())
