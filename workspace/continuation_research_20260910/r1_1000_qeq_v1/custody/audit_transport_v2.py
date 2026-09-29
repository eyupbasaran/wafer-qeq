"""Independent saved-output custody gate; never launches source or solver code."""
import argparse
import base64
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import re
import stat
import time

HERE=Path(__file__).resolve().parent
BASE=HERE.parent
REMOTE='/home/ubuntu/qeq-r1-1000-source-20260910-v1'
INPUT_MANIFEST_SHA='a31abbcf7955495438bad01ad7106e16a41d4f6a3047385e5592e96f51ebb4b9'
PROVENANCE_SHA='5da5e6a5d18f6ce9c423428a94655b0ec39cdb6ae293df8ddf3aa2c7b690d4c8'
ACCEPTED_AUDIT_SHA='afd22c70b8a6eb2763cb8eb1ebec9b5f53fbc67be4016cc8a401b38df2c9f508'
SOURCE_DUMP_SHA='7c32bd4f090331bb281486832eedf075a0755d9acb214ffe08f17e7db2897699'
INPUT_NAMES={'original.in.water.qeq','original.data.water','qeq_ff.water','LICENSE',
             'data.water','stock.in','exporter.in','snapshot-provenance.json'}
ORIGINAL={
 'original.in.water.qeq':'65f498f8c5f0490bd8f71c221c4a133460da93329f454afef5606ce92673fc87',
 'original.data.water':'6838a18d795410012ddc4810c4efdf615154de9eff75d807ed481f4a697f7f3f',
 'qeq_ff.water':'526dea2d55d748caed94734139dda66064e194f74f46eee9b0f511eead38b7d1',
 'LICENSE':'be38e38d9482c2beae35408e413045b4363e0e067b0d9f31549047948637a7ed'}
BINARIES={
 'stock':['/home/ubuntu/waferqeq-tools/lammps-c4fe7a5b/src/lmp_serial','b1f50c8155c4150e7b1292796ae10d9f67ce0c0269df1dbdb540c09eb244319b'],
 'exporter':['/home/ubuntu/waferqeq-tools/lammps-export-c4fe/src/lmp_serial','3b67d0883989aa798177fbeded777afc61863d93f4d19b343c9939bf7943e70e']}
LIMITS=dict(cpu_seconds=60,wall_seconds=90,address_space_bytes=6*1024**3,
 per_file_bytes=96*1024**2,total_output_bytes=128*1024**2,free_disk_floor_bytes=512*1024**2,
 sample_seconds=0.1,cleanup_seconds=10,wire_bytes=180*1024**2,sampled_limits_are_not_hard_quotas=True)
ENV=dict(PATH='/usr/bin:/bin',HOME='/home/ubuntu',LANG='C',LC_ALL='C',OMP_NUM_THREADS='1')
CHILD_INTENT_KEYS={'arm','binary_path','binary_sha256','command','environment','namespace','limits','utc_started'}
EXPECTED_FILES={f'inputs/{n}' for n in INPUT_NAMES}|{'protocol.json','intent.json','result.json','evidence-manifest.json'}
for _arm in ('stock','exporter'):
    EXPECTED_FILES|={f'{_arm}/{n}' for n in ('data.water','qeq_ff.water','in.run0','stdout.txt','stderr.txt','log.lammps','state.dump','intent.json','result.json')}
EXPECTED_FILES.add('exporter/raw/waferqeq_1_0.wqeq')
X_WARNING=re.compile(r'^WARNING: Changed valency_val to valency_boc for X(?: \([^\r\n]*:\d+\))?$')
LOOP=re.compile(r'^Loop time of (\S+) on (\d+) procs for (\d+) steps with (\d+) atoms$')


def need(ok,why):
    if not ok:raise ValueError(why)


def sha(data):return hashlib.sha256(data).hexdigest()


def canonical(value):return (json.dumps(value,indent=2,allow_nan=False)+'\n').encode()


def read(path,cap=96*1024**2):
    st=path.lstat();need(stat.S_ISREG(st.st_mode) and not path.is_symlink(),'regular file '+str(path))
    need(0<=st.st_size<=cap,'bounded file '+str(path))
    return path.read_bytes()


def jread(path):return json.loads(read(path))


def finite(value,why):
    need(type(value) in (int,float) and math.isfinite(value),why+' finite numeric')
    return value


def utc(value):
    result=datetime.fromisoformat(value)
    need(result.utcoffset() is not None and result.utcoffset().total_seconds()==0,'UTC timestamp')
    return result


def check_logs(stdout,log,stderr):
    need(not stderr.strip(),'unexpected source stderr')
    observations=[]
    for data in (stdout,log):
        text=data.decode();loops=[];warnings=[]
        for line in text.splitlines():
            line=line.strip()
            if 'WARNING:' in line:
                need(X_WARNING.fullmatch(line) is not None,'unexpected source warning');warnings.append(line)
            need(re.search(r'\bERROR(?: on proc \d+)?:',line) is None,'source ERROR')
            match=LOOP.fullmatch(line)
            if match:
                elapsed=float(match[1]);need(math.isfinite(elapsed) and elapsed>=0,'finite loop time')
                need(tuple(map(int,match.group(2,3,4)))==(1,0,3000),'exact serial zero-step3000atom loop')
                loops.append(elapsed)
        need(len(loops)==1,'exactly one completed run0 Loop line')
        observations.append(dict(loop_seconds=loops[0],allowed_warnings=warnings))
    need(observations[0]==observations[1],'stdout/log loop and warning agreement')
    return observations[0]


def check_child(arm,result,intent):
    binary,wanted=BINARIES[arm]
    env=dict(ENV)
    if arm=='exporter':env['WAFERQEQ_EXPORT_DIR']=REMOTE+'/exporter/raw'
    fixed=dict(arm=arm,binary_path=binary,binary_sha256=wanted,
        command=[binary,'-in','in.run0','-log','log.lammps'],environment=env,
        namespace=REMOTE+'/'+arm,limits=LIMITS,utc_started=result['utc_started'])
    need(set(intent)==CHILD_INTENT_KEYS and intent==fixed,'exact child intent '+arm)
    need(all(result.get(k)==v for k,v in fixed.items()),'child identity '+arm)
    need(type(result.get('source_process_count')) is int and result['source_process_count']==1,'one source child '+arm)
    need(type(result.get('pid')) is int and result['pid']>0,'source PID '+arm)
    need(result.get('returncode')==0 and result.get('known_terminated') is True and result.get('process_passed') is True,'completed source '+arm)
    need(result.get('guard_failure') is None and result.get('cleanup_errors')==[],'no guard/cleanup failure '+arm)
    wall=finite(result['elapsed_seconds'],'child wall');user=finite(result['cpu_user_seconds'],'child user CPU');system=finite(result['cpu_system_seconds'],'child system CPU')
    need(0<=wall<=90 and user>=0 and system>=0 and user+system<=60,'child resource allowance '+arm)
    need(0<=finite(result['peak_output_bytes'],'sampled output')<=LIMITS['total_output_bytes'],'sampled output bound')
    need(finite(result['min_free_bytes'],'sampled disk')>=LIMITS['free_disk_floor_bytes'],'sampled disk floor')
    need(utc(result['utc_started'])<=utc(result['utc_finished']),'child timestamp order')
    return dict(pid=result['pid'],cpu_seconds=user+system,elapsed_seconds=wall)


def inspect_inventory(root):
    names=set()
    for path in root.rglob('*'):
        st=path.lstat()
        need(not path.is_symlink(),'no evidence symlinks')
        if stat.S_ISREG(st.st_mode):names.add(path.relative_to(root).as_posix())
        else:need(stat.S_ISDIR(st.st_mode),'no special evidence files')
    need(names==EXPECTED_FILES,'exact31-file evidence inventory')


def audit(base,seal_sha256):
    started=time.perf_counter();cpu=time.process_time()
    need(re.fullmatch('[0-9a-f]{64}',seal_sha256) is not None,'explicit reviewed seal SHA')
    seal_bytes=read(base/'prepared/seal.json');need(sha(seal_bytes)==seal_sha256,'reviewed seal identity')
    seal=json.loads(seal_bytes)
    expected_seal_keys={'payload_sha256','remote_script_sha256','launcher_sha256','plan_sha256','input_manifest_sha256'}
    need(set(seal)==expected_seal_keys,'seal exact fields')
    for filename,key in [('remote_pair.py','remote_script_sha256'),('launch_pair.py','launcher_sha256'),('PLAN.md','plan_sha256')]:
        need(sha(read(base/filename))==seal[key],'sealed source '+filename)
    manifest_bytes=read(base/'input/prepared/manifest.json')
    need(sha(manifest_bytes)==INPUT_MANIFEST_SHA==seal['input_manifest_sha256'],'pinned input manifest')
    input_manifest=json.loads(manifest_bytes)
    need(set(input_manifest['files'])==INPUT_NAMES,'eight prepared inputs')
    payload_bytes=read(base/'prepared/payload.json',3*1024**2)
    need(sha(payload_bytes)==seal['payload_sha256'],'sealed payload bytes')
    payload=json.loads(payload_bytes);need(set(payload)=={'files','protocol'},'payload keys')
    need(set(payload['files'])==INPUT_NAMES,'payload exact inputs')
    inputs={}
    for name,meta in payload['files'].items():
        need(set(meta)=={'base64','size','sha256'},'payload file metadata')
        data=base64.b64decode(meta['base64'],validate=True)
        identity=dict(size=len(data),sha256=sha(data))
        need(identity==input_manifest['files'][name] and identity=={k:meta[k] for k in ('size','sha256')},'input content identity '+name)
        need(data==read(base/'prepared'/name)==read(base/'input/prepared'/name),'prepared copies '+name)
        if name in ORIGINAL:need(sha(data)==ORIGINAL[name],'original source pin '+name)
        inputs[name]=data
    need(sha(inputs['snapshot-provenance.json'])==PROVENANCE_SHA,'snapshot provenance pin')
    provenance=json.loads(inputs['snapshot-provenance.json'])
    need(provenance['source_pins']['accepted_audit_sha256']==ACCEPTED_AUDIT_SHA and provenance['source_pins']['state_dump_sha256']==SOURCE_DUMP_SHA,'accepted source lineage')
    need(provenance['sample']=='R1_1000' and provenance['source_timestep']==1000 and provenance['replay_timestep']==0,'geometry/replay distinction')
    need(inputs['exporter.in']==inputs['stock.in'].replace(b'qeq/reaxff ',b'qeq/reaxff/export '),'only exporter fix differs')
    for name in ('stock.in','exporter.in'):
        runs=[line.split() for line in inputs[name].decode().splitlines() if line.split()[:1]==['run']]
        need(runs==[['run','0']],'no integrated MD')
    expected_protocol=dict(plan_sha256=seal['plan_sha256'],input_manifest_sha256=INPUT_MANIFEST_SHA,
        input_identities=input_manifest['files'],source_case='R1_1000',geometry_timestep=1000,
        source_timestep=0,integrated_steps=0,binaries=BINARIES,native_tolerance=1e-6,max_iterations=400,fresh_fix=True,
        scope='matched stock/exporter run0 qualification of evolved geometry; no integration',limits=LIMITS)
    need(payload['protocol']==expected_protocol,'exact payload protocol')
    sealed_protocol_bytes=canonical(payload['protocol'])
    need(read(base/'prepared/protocol.json')==sealed_protocol_bytes,'prepared protocol exact LF serialization')
    intent=jread(base/'launch-intent.json')
    need(set(intent)=={'utc','host','namespace','one_ssh_process','retry','transport_seconds','seal'},'local launch intent fields')
    need(intent['host']=='ubuntu@13.48.56.68' and intent['namespace']==REMOTE and intent['one_ssh_process'] is True and intent['retry'] is False and intent['transport_seconds']==240 and intent['seal']==seal,'local launch intent')
    utc(intent['utc'])
    transport=jread(base/'transport-capture/capture.json')
    need(transport.get('returncode')==0 and transport.get('failure') is None and transport.get('known_terminated') is True and transport.get('stream_errors')==[] and transport.get('process_passed') is True and 'retrieval_failure' not in transport,'successful complete transport')
    need(type(transport.get('ssh_process_count')) is int and transport['ssh_process_count']==1,'one SSH process')
    need((transport['transport_limit_seconds'],transport['active_wait_seconds'],transport['cleanup_reserve_seconds'])==(240,232,8),'transport allowances')
    need(0<=finite(transport['elapsed_seconds'],'transport elapsed')<=240,'transport measured duration')
    need(not read(base/'transport-capture/stderr.raw',1024**2).strip(),'unexpected transport stderr')
    wire=read(base/'transport-capture/stdout.wire.json',LIMITS['wire_bytes'])
    envelope=json.loads(wire)
    need(set(envelope)=={'schema','result','manifest','manifest_sha256','files'} and envelope['schema']=='qeq-r1-1000-source-pair-v1','wire envelope')
    need(set(envelope['files'])==EXPECTED_FILES and set(envelope['manifest'])==EXPECTED_FILES-{'evidence-manifest.json'},'wire exact31-file inventory')
    retrieved=base/'retrieved';inspect_inventory(retrieved)
    total=0
    for name,meta in envelope['files'].items():
        need(set(meta)=={'size','sha256','base64'},'wire metadata')
        data=base64.b64decode(meta['base64'],validate=True)
        need(type(meta['size']) is int and len(data)==meta['size']<=LIMITS['per_file_bytes'] and sha(data)==meta['sha256'],'wire content '+name)
        local=read(retrieved/name)
        need(local==data,'retrieved/wire byte identity '+name)
        if name!='evidence-manifest.json':need(envelope['manifest'][name]==dict(size=len(data),sha256=sha(data)),'manifest entry '+name)
        total+=len(data)
    need(total<=LIMITS['total_output_bytes'],'total output allowance')
    need(transport['retrieved_files']==31 and transport['retrieved_bytes']==total,'transport count/bytes receipt')
    remote_manifest=read(retrieved/'evidence-manifest.json')
    need(sha(remote_manifest)==envelope['manifest_sha256'] and json.loads(remote_manifest)==envelope['manifest'],'remote manifest identity')
    need(read(retrieved/'protocol.json')==sealed_protocol_bytes,'remote protocol exact LF serialization')
    for name,data in inputs.items():need(read(retrieved/'inputs'/name)==data,'remote input copy '+name)
    result=jread(retrieved/'result.json');need(result==envelope['result'],'wire/root result agreement')
    need(result['namespace']==REMOTE and result['hostname']=='ip-172-31-47-234' and result['uid']==1000,'remote identity')
    need(result['limits']==LIMITS and result['binaries']==BINARIES and result['payload_sha256']==seal['payload_sha256'] and result['input_identities']==input_manifest['files'],'root result bindings')
    need(set(result['runs'])=={'stock','exporter'} and result['process_passed'] is True,'completed exact source pair')
    parent_intent=jread(retrieved/'intent.json')
    expected_parent={k:v for k,v in result.items() if k not in ('runs','process_passed','utc_finished')};expected_parent['runs']={}
    need(parent_intent==expected_parent,'root intent/result binding')
    arm_results={};logs={}
    for arm in ('stock','exporter'):
        child=jread(retrieved/arm/'result.json');need(child==result['runs'][arm],'child/root result agreement')
        arm_results[arm]=check_child(arm,child,jread(retrieved/arm/'intent.json'))
        for target,source in [('data.water','data.water'),('qeq_ff.water','qeq_ff.water'),('in.run0',arm+'.in')]:
            need(read(retrieved/arm/target)==inputs[source],'exact arm input '+arm+'/'+target)
        logs[arm]=check_logs(read(retrieved/arm/'stdout.txt'),read(retrieved/arm/'log.lammps'),read(retrieved/arm/'stderr.txt'))
    need(arm_results['stock']['pid']!=arm_results['exporter']['pid'],'distinct source process records')
    stock=result['runs']['stock'];exporter=result['runs']['exporter']
    need(utc(result['utc_started'])<=utc(stock['utc_started'])<=utc(stock['utc_finished'])<=utc(exporter['utc_started'])<=utc(exporter['utc_finished'])<=utc(result['utc_finished']),'sequential stock then exporter')
    a=read(retrieved/'stock/state.dump');b=read(retrieved/'exporter/state.dump')
    need(len(a)>0 and a==b,'byte-identical nonempty stock/exporter dumps')
    raw=read(retrieved/'exporter/raw/waferqeq_1_0.wqeq');need(len(raw)>0,'nonempty single raw frame')
    return dict(status='PASS_R1_1000_SOURCE_PAIR_CUSTODY',scope='Saved transport/process/log/input identity only',
        seal_sha256=seal_sha256,seal=seal,wire_sha256=sha(wire),manifest_sha256=envelope['manifest_sha256'],
        input_manifest_sha256=INPUT_MANIFEST_SHA,provenance_sha256=PROVENANCE_SHA,
        retrieved_files=31,retrieved_bytes=total,source_process_count=2,ssh_process_count=1,
        arms=arm_results,logs=logs,dump_sha256=sha(a),raw_frame_bytes=len(raw),raw_frame_sha256=sha(raw),
        numerical_QEq_qualification=False,operator_reconstruction=False,zero_predictor_history_verified=False,
        sampled_limits_are_not_hard_peak_proofs=True,source_or_solver_invocations_by_auditor=0,
        active_wall_seconds=time.perf_counter()-started,cpu_seconds=time.process_time()-cpu)


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--seal-sha256',required=True);ap.add_argument('--output',required=True);args=ap.parse_args()
    output=Path(args.output);output.mkdir()
    try:
        result=audit(BASE,args.seal_sha256)
        result['auditor_sha256']=sha(Path(__file__).read_bytes())
        code=0
    except Exception as exc:
        result=dict(status='FAIL_CUSTODY',failure=repr(exc),auditor_sha256=sha(Path(__file__).read_bytes()),
                    numerical_QEq_qualification=False,source_or_solver_invocations_by_auditor=0)
        code=2
    with (output/'result.json').open('xb') as f:f.write(canonical(result))
    print(json.dumps(result,indent=2));raise SystemExit(code)
