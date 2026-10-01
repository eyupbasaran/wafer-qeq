"""Single-dispatch source campaign. Any uncertain stage stops: no automatic retry."""
import argparse,base64,hashlib,importlib.util,io,json,tarfile,time
from pathlib import Path
from datetime import datetime,timezone
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
def ident(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def adapter():
    p=ROOT/'continuation_research_20260928/dense_runtime_tools_v1/adapter.py';raw=p.read_bytes()
    assert ident(raw)['sha256']=='0108d324782116a5b22d3e806cfa15d69e53953db94f0b354e60eafe2d3e9dd6'
    s=importlib.util.spec_from_file_location('source_custody_adapter',p);m=importlib.util.module_from_spec(s);exec(compile(raw,str(p),'exec'),m.__dict__)
    return m.low_control()
def frozen():
    prep=json.loads((HERE/'PREPARATION.json').read_bytes())
    for name,pin in prep['files'].items():assert ident((HERE/name).read_bytes())['sha256']==pin,'Frozen '+name
    for name,pin in prep['validator_dependencies'].items():assert ident((ROOT/'waferqeq-lammps-export/tools'/name).read_bytes())['sha256']==pin,'Frozen validator dependency'
    assert json.loads((HERE/'QUALIFICATION.json').read_bytes())['status']=='PASS_LOCAL_HARNESS_TESTS'
    return prep
def verify_local(out,manifest,receipt_sha,c):
    target=out/'retrieval-v1/retrieved';raw=(target/'retrieval-manifest.json').read_bytes();r=json.loads(raw)
    assert ident(raw)['sha256']==receipt_sha and r['job']==manifest['job']
    assert {p.relative_to(target).as_posix() for p in target.rglob('*') if p.is_file()}==set(r['files'])|{'retrieval-manifest.json'}
    for name,pin in r['files'].items():c.safe(name);assert ident((target/name).read_bytes())==pin
    assert json.loads((target/'manifest.json').read_bytes())==manifest
    for name,pin in manifest['files'].items():assert ident((target/'inputs'/name).read_bytes())==pin
    op=json.loads((target/'operation.json').read_bytes());assert op['all_groups_terminal']
    assert op['compile_invocations']==op['cerebras_runtime_sessions']==0
    return r,op
def run(case):
    prep=frozen();c=adapter();sr=json.loads((HERE/'SOURCE_RECEIPT.json').read_bytes())
    deadline=datetime(2026,10,1,9,tzinfo=timezone.utc).timestamp();assert time.time()+1800<deadline
    assert case in [r['case'] for r in prep['cases']]
    out=HERE/'runs-v1'/case;out.mkdir(parents=True,exist_ok=False)
    payload={p.name:p.read_bytes() for p in (HERE/'original-source'/case).iterdir()}
    payload.update({p.name:p.read_bytes() for p in (HERE/'prepared'/case).iterdir()})
    job='qeq-prospective-neutrality-'+case.lower()+'-20261001-v1'
    manifest=dict(schema='source-case-v1',case=case,job=job,namespace='/home/ubuntu/'+job,
        instance_id='i-05427334d0e0bf830',boot_id='f8e6ec29-0289-483e-b26e-de0fb325fd54',deadline_epoch=deadline,
        guard_sha256='bff325b489fb89b08be88da4b1449e1fc4e8952556f77cfa5fcff39e49d7dc83',binaries=sr['binaries'],
        preparation_sha256=ident((HERE/'PREPARATION.json').read_bytes())['sha256'],
        protocol_sha256=prep['files']['PROTOCOL.json'],remote_run_sha256=prep['files']['remote_run.py'],
        files={n:ident(v) for n,v in payload.items()})
    c.save(out/'manifest.json',manifest)
    code='manifest='+repr(manifest)+'\nfiles='+repr({n:base64.b64encode(v).decode() for n,v in payload.items()})+'\n'+(HERE/'remote_run.py').read_text()
    compile(code,'source-case-remote','exec')
    capture,stdout=c.run_once(out,'launch-v1',c.ssh('13.49.240.46'),code,700)
    terminal=json.loads(stdout);assert terminal['job']==job and terminal['all_groups_terminal']
    c.save(capture/'result.json',terminal);receipt_sha=terminal['receipt_sha256']
    prefix='manifest='+repr(manifest)+'\nreceipt_sha='+repr(receipt_sha)+'\n'
    raw_code=(HERE/'remote_custody.py').read_text()
    capture,archive=c.run_once(out,'retrieval-v1',c.ssh('13.49.240.46'),prefix+"action='collect'\n"+raw_code,180)
    assert len(archive)<=256*1024**2
    with tarfile.open(fileobj=io.BytesIO(archive),mode='r:gz') as tar:
        members=tar.getmembers();assert len(members)<=512 and len({m.name for m in members})==len(members)
        assert sum(m.size for m in members)<=513*1024**2
        target=capture/'retrieved';target.mkdir()
        for member in members:
            c.safe(member.name);assert member.isfile()
            path=target/member.name;path.parent.mkdir(parents=True,exist_ok=True);c.save_bytes(path,tar.extractfile(member).read())
    receipt,op=verify_local(out,manifest,receipt_sha,c)
    c.save(capture/'result.json',dict(status='PASS_COMPLETE_RETRIEVAL',receipt_sha256=receipt_sha,archive=ident(archive),files=len(receipt['files']),operation=op))
    verify_local(out,manifest,receipt_sha,c)
    cap,raw=c.run_once(out,'acknowledgement-v1',c.ssh('13.49.240.46'),prefix+"action='ack'\n"+raw_code,90)
    ack=json.loads(raw);assert ack['status']=='PASS_EXACT_RECEIPT_ACKNOWLEDGED_UNARMED' and ack['receipt_sha256']==receipt_sha
    c.save(cap/'result.json',ack)
    result=dict(case=case,status=op['status'],source_calls_requested=op['source_calls_requested'],runs=op['runs'],complete_retrieval=True,ack=ack)
    c.save(out/'RESULT.json',result);print(json.dumps(result),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('case',choices=['AuO','FeOH3','ZnOH2']);run(p.parse_args().case)
