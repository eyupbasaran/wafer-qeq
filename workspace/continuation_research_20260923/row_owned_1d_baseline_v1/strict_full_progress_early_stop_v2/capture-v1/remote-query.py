namespace='/home/ubuntu/qeq-row-owned1d-strict-full-progress-20260923-runtime-v1'
job='qeq-row-owned1d-strict-full-progress-runtime-v1-20260923'
boot='41b13af5-1e8d-451a-95b9-897015cb561b'
package_manifest_sha='3f54975ea18c650858554a8e99595b5ad13d3fbb929fbf260f643591203d2fa3'

import hashlib,importlib.util,json,os,stat,time
from pathlib import Path
root=Path(namespace)
def need(v,label):
    if not v:raise ValueError(label)
def read(path,limit):
    s=path.lstat()
    need(stat.S_ISREG(s.st_mode) and not path.is_symlink() and s.st_uid==1000 and s.st_size<=limit,'Owned bounded record')
    return path.read_bytes()
def proc(pid):
    raw=(Path('/proc')/str(pid)/'stat').read_text();f=raw[raw.rfind(')')+2:].split()
    return dict(pid=pid,state=f[0],ppid=int(f[1]),pgid=int(f[2]),sid=int(f[3]),start_ticks=int(f[19]))
need(os.getuid()==1000 and Path('/proc/sys/kernel/random/boot_id').read_text().strip()==boot,'Exact user and boot')
need(Path('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip()=='i-05427334d0e0bf830','Exact authorized instance')
s=root.lstat();need(root.is_dir() and not root.is_symlink() and s.st_uid==1000 and stat.S_IMODE(s.st_mode)==0o700,'Exact private namespace')
raw=read(root/'package-manifest.json',1048576)
need(hashlib.sha256(raw).hexdigest()==package_manifest_sha,'Exact launched package manifest')
manifest=json.loads(raw)
need(manifest['remote_namespace']==namespace and manifest['runtime_sessions']==1 and manifest['compile_invocations']==0,'One intended runtime')
owner=json.loads(read(root/'.transport/bootstrap-owner.json',8192))
need(owner==dict(pid=23264,pgid=23264,sid=23264,start_ticks=7095183,role='detached-bootstrap'),'Exact original bootstrap')
live_boot=proc(owner['pid']);need(live_boot['start_ticks']==owner['start_ticks'] and live_boot['pgid']==owner['pgid'],'Live original publisher')
if (root/'logs/runtime.status.json').exists() or (root/'operation.json').exists():
    print(json.dumps(dict(status='NO_SIGNAL_TERMINAL_RECORD_ALREADY_PRESENT',job=job,signals=[],remote_file_writes=0)))
else:
    runtime=json.loads(read(root/'logs/runtime.owner.json',8192))
    need(runtime['role']=='runtime' and type(runtime['pid']) is int and runtime['pid']==runtime['pgid'] and runtime['pid']>1,'Owned SDK process group')
    p=proc(runtime['pid']);need(p['start_ticks']==runtime['start_ticks'] and p['pgid']==p['sid']==runtime['pgid'],'No PID reuse')
    supervisor=proc(p['ppid']);need(supervisor['ppid']==owner['pid'] and supervisor['sid']==supervisor['pgid']==supervisor['pid'],'SDK child of this exact detached operation')
    supervisor_command=read(Path('/proc')/str(supervisor['pid'])/'cmdline',16384).replace(b'\x00',b' ').decode()
    need(str(root/'remote_once.py') in supervisor_command,'Original operation supervisor')
    def exact_observed_tree():
        expected=[{'pid': 23266, 'ppid': 23265, 'pgid': 23266, 'sid': 23266, 'start_ticks': 7095667}, {'pid': 23289, 'ppid': 23266, 'pgid': 23266, 'sid': 23266, 'start_ticks': 7095670}, {'pid': 23316, 'ppid': 23289, 'pgid': 23266, 'sid': 23266, 'start_ticks': 7095675}]
        commands=['Apptainer runtime parent: sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif ', 'appinit', '/python/python-x86_64/bin/python -B /home/ubuntu/qeq-row-owned1d-strict-full-progress-20260923-runtime-v1/simulator_driver.py --build /home/ubuntu/qeq-row-owned1d-strict-full-progress-20260923-runtime-v1/build --fixture /home/ubuntu/qeq-row-owned1d-strict-full-progress-20260923-runtime-v1/fixture --output /home/ubuntu/qeq-row-owned1d-strict-full-progress-20260923-runtime-v1/output --fixture-manifest-sha256 7ca9c135e52f6b4c6e5f7a9567c694358351a8d72ef3e80bb3f88c8300c86308 --candidate-manifest /home/ubuntu/qeq-row-owned1d-strict-full-progress-20260923-runtime-v1/candidate-manifest.json --compile-receipt /home/ubuntu/qeq-row-owned1d-strict-full-progress-20260923-runtime-v1/provenance/compile-receipt.json --compile-receipt-sha256 0c12b5d27e3cac11a166db585fd9a83b3ce1dcd3460c7047ef21c7eda5bc5208 ']
        need(runtime['pid']==23266 and runtime['pgid']==23266 and runtime['start_ticks']==7095667,'Exact retained runtime owner')
        for want,command in zip(expected,commands):
            observed=proc(want['pid'])
            need({k:observed[k] for k in want}==want and observed['state']!='Z','Exact live observed process ancestry')
            actual=read(Path('/proc')/str(want['pid'])/'cmdline',16384).replace(b'\x00',b' ').decode()
            need((actual.strip()==command if want['pid']==23289 else actual==command),'Exact observed command (appinit padding ignored)')
            expected_cwd='/' if want['pid']==23266 else '/home/ubuntu/qeq-row-owned1d-strict-full-progress-20260923-runtime-v1'
            need(os.readlink('/proc/'+str(want['pid'])+'/cwd')==expected_cwd,'Exact observed working namespace')
    exact_observed_tree()
    helper=root/'process_support.py';helper_raw=read(helper,65536)
    need(hashlib.sha256(helper_raw).hexdigest()==manifest['files']['process_support.py']['sha256'],'Reviewed owned-group helper')
    spec=importlib.util.spec_from_file_location('owned_stop_support',helper);support=importlib.util.module_from_spec(spec);spec.loader.exec_module(support)
    rss,members=support.group_state(runtime['pgid']);need(runtime['pid'] in members and owner['pid'] not in members and supervisor['pid'] not in members,'Publisher excluded from signal group')
    exact_observed_tree() # Revalidate immediately before signalling only the owned SDK group.
    stopped=support.terminate_group(runtime['pgid'])
    need(stopped['known_terminated'],'Owned SDK group completely stopped')
    print(json.dumps(dict(status='PASS_MANUAL_OPERATIONAL_EARLY_STOP',job=job,reason='Observed full-size simulator cost exceeds useful bounded-run window; preserve partial result, no numerical acceptance',
        owner=runtime,supervisor=supervisor,bootstrap=owner,group_members_before=members,termination=stopped,
        publisher_signalled=False,remote_file_writes=0,automatic_retry=False,scientific_success=False)))
