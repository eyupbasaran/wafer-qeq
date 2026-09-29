"""Bounded SDK-bridge compile adapter; no simulator or cleanup capability.

Reuse authenticated current-window process/bootstrap/custody implementations.
Only the source schema/namespace and full SDK compiler parameters differ.
Every prepare/launch/capture output remains exclusive. No automatic retry.
"""
import argparse
import base64
import importlib.util
import json
from pathlib import Path
import re
import sys
import time

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
BASE=ROOT/'continuation_research_20260926/experiment_control_v2'
PINS={
    'control.py':'0e6f1dc2579953200d6d3786215b8f554e5670d703af260aa22c0fb347fcb6c0',
    'remote_compile.py':'c23a577ad702e1fe783ac156cb1a1d9f2fa46842308d60a994aa384161844386',
    'bootstrap.py':'3f8bcc8b9627eab2575bad711a46e8b6e7c649bee59d3dfbb6bd4cfad417d246',
    'acknowledge.py':'2ae0ce36aeba73a26b9c21173343b39e7c55da9a5782ebfdefff4c3f9268ffc2',
}
PARAMS=dict(nrows=3000,ncols=3000,pcols=40,prows=25,max_local_nnz=1380,
            max_local_nnz_cols=75,max_local_nnz_rows=120,local_vec_sz=3,
            local_out_vec_sz=3,y_pad_start_row_idx=120)
INPUT_SHA='b5e6a2910397064eb90695bfc6c7d7b683fa05468cb451c9df95e81421e3a880'
POLICY='prevalidated-immutable-static-plan-sdk-ordinary-two-h-v1'
FAULT='Authenticated immutable matrix and transpose plan; arbitrary post-admission static-memory corruption excluded; all dynamic outputs and lifecycle require independent acceptance'

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m)
    return m

def dependencies():
    import hashlib
    for name,sha in PINS.items():
        p=BASE/name
        if not p.is_file() or p.is_symlink() or hashlib.sha256(p.read_bytes()).hexdigest()!=sha:
            raise ValueError('Authenticated dependency changed: '+name)
    c=load('sdk_bridge_base_control',BASE/'control.py')
    sys.modules['control']=c
    a=load('sdk_bridge_base_ack',BASE/'acknowledge.py')
    return c,a

def replace_once(text,before,after):
    if text.count(before)!=1:raise ValueError('Nonunique remote adaptation anchor')
    return text.replace(before,after)

def remote_source(c):
    text=c.regular(BASE/'remote_compile.py').decode()
    text=replace_once(text,"m['params']==dict(pcols=40,prows=25)","m['params']=="+repr(PARAMS))
    text=replace_once(text,"candidate['params']==m['params'] and candidate['arm']==m['arm']",
        "candidate['params']==dict(pcols=40,prows=25) and candidate['compiler_params']==m['params'] and candidate['arm']==m['arm']=='sdk'")
    text=replace_once(text,"'--params=pcols:40,prows:25'",
        "'--params='+','.join(str(k)+':'+str(v) for k,v in m['params'].items())")
    compile(text,'sdk-bridge-remote-compile','exec')
    return text.encode()

def validate_candidate(c,candidate):
    raw=c.regular(candidate/'manifest.json');cm=json.loads(raw)
    c.need(cm['arm']=='sdk' and cm['params']==dict(pcols=40,prows=25) and
           cm['compiler_params']==PARAMS,'Exact SDK bridge parameters')
    c.need(cm['execution_policy']==POLICY and cm['fault_model']==FAULT and
           cm['fixture']==dict(bytes=15917,sha256=INPUT_SHA),
           'Prospective matching policy and input identity')
    names=set(cm['sources'])
    c.need({'kernel.csl','layout.csl','hypersparse_spmv/pe.csl'}<=names,'SDK source entrypoints')
    c.need({'matrix/pe_%04d.csl'%o for o in range(1000)}<=names,'All 1000 initialized owners')
    c.need(1000<len(names)<1200,'Bounded all-owner SDK source inventory')
    actual={p.relative_to(candidate/'source').as_posix() for p in (candidate/'source').rglob('*') if p.is_file()}
    c.need(actual==names,'Closed source tree')
    files={'candidate-manifest.json':raw,'remote_compile.py':remote_source(c)}
    for name,pin in cm['sources'].items():
        c.safe(name);data=c.regular(candidate/'source'/name)
        c.need(c.ident(data)==pin,'Exact SDK source '+name);files['source/'+name]=data
    return cm,raw,files

def prepare(c,candidate,output,version):
    c.need(re.fullmatch(r'v[1-9][0-9]*',version),'Fresh named version')
    cm,raw,files=validate_candidate(c,candidate)
    for name,(path,pin) in c.HELPERS.items():
        data=c.regular(path);c.need(c.ident(data)['sha256']==pin,'Qualified helper '+name);files[name]=data
    namespace='/home/ubuntu/qeq-sdkbridge3000-20260926-compile-'+version
    job='qeq-sdkbridge3000-compile-'+version+'-20260926'
    m=dict(schema='operator3000-compile-v1',kind='compile',arm='sdk',params=PARAMS,
        namespace=namespace,job=job,instance_id='i-05427334d0e0bf830',boot_id=c.BOOT,
        deadline_epoch=c.DEADLINE,guard_sha256=c.GUARD_SHA,compile_seconds=1200,
        automatic_retry=False,candidate_manifest_sha256=c.ident(raw)['sha256'],
        fixture_input_sha256=INPUT_SHA,execution_policy=POLICY,fault_model=FAULT,
        adapter=c.ident(c.regular(Path(__file__))),
        files={n:c.ident(v) for n,v in files.items()})
    files['package-manifest.json']=json.dumps(m,indent=2,allow_nan=False).encode()
    packed=c.package(files)
    c.need(len(packed)<=192*1048576 and sum(map(len,files.values()))<=256*1048576,'Bounded package')
    boot=c.regular(BASE/'bootstrap.py').decode()
    code='manifest='+repr(m)+'\npackage_sha='+repr(c.ident(packed)['sha256'])+'\npackage64='+repr(base64.b64encode(packed).decode())+'\n'+boot
    compile(code,'sdk-bridge-detached-bootstrap','exec')
    output.mkdir(parents=True,exist_ok=False)
    c.save_bytes(output/'package.tar.gz',packed);c.save_bytes(output/'bootstrap.py',code.encode())
    c.save(output/'preparation.json',dict(manifest=m,package=c.ident(packed),bootstrap=c.ident(code.encode()),
        command=c.ssh('13.49.240.46'),controller=c.ident(c.regular(BASE/'control.py')),
        adapter=c.ident(c.regular(Path(__file__))),dependencies=PINS,
        candidate_path=str(candidate.resolve()),network_connections=0))
    return dict(status='PASS_LOCAL_SDK_BRIDGE_COMPILE_PREPARATION_ONLY',namespace=namespace,
                source_files=len(cm['sources']),package_bytes=len(packed),remote_writes=0)

def prepared(c,output):
    p=c.prepared(output);m=p['manifest']
    c.need(p['adapter']==m['adapter']==c.ident(c.regular(Path(__file__))) and p['dependencies']==PINS,
           'Frozen SDK adapter and dependencies')
    c.need(m['arm']=='sdk' and m['params']==PARAMS and m['execution_policy']==POLICY and m['fault_model']==FAULT and
           m['fixture_input_sha256']==INPUT_SHA,'SDK manifest scope')
    c.need(re.fullmatch('/home/ubuntu/qeq-sdkbridge3000-20260926-compile-v[1-9][0-9]*',m['namespace']),
           'Separate SDK namespace')
    c.need(m['files']['remote_compile.py']==c.ident(remote_source(c)),'Exact adapted remote compiler')
    return p

def acknowledge(c,a,output,verify):
    p,result=a.verify(output)
    if verify:return dict(status='PASS_LOCAL_ACK_REVIEW_ONLY',receipt_sha256=result['receipt_sha256'])
    code='manifest='+repr(p['manifest'])+'\nreceipt_sha='+repr(result['receipt_sha256'])+'\n'+a.REMOTE
    capture,raw=c.run_once(output,'acknowledgement-v1',p['command'],code,120)
    response=json.loads(raw)
    c.need(response['status']=='PASS_EXACT_RECEIPT_ACKNOWLEDGED' and
           response['receipt_sha256']==result['receipt_sha256'],'Exact actual receipt ACK')
    c.save(capture/'result.json',response);return response

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['prepare','launch','progress','collect','acknowledge','verify-ack'])
    p.add_argument('--candidate',type=Path);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--version',default='v1');args=p.parse_args();c,a=dependencies()
    if args.action=='prepare':result=prepare(c,args.candidate,args.output,args.version)
    else:
        prepared(c,args.output)
        if args.action=='launch':
            c.need(time.time()+1680+5820<c.DEADLINE,'Entire compile, prospective runtime and publication window fits')
            result=c.launch(args.output)
        elif args.action in ('progress','collect'):result=c.collect(args.output,args.action=='progress')
        else:result=acknowledge(c,a,args.output,args.action=='verify-ack')
    print(json.dumps(result,indent=2,allow_nan=False))

if __name__=='__main__':
    try:main()
    except Exception as exc:print('FAIL_CLOSED: '+repr(exc),file=sys.stderr);sys.exit(2)
