
import hashlib,json,os,pathlib,shutil,signal,subprocess
P=pathlib.Path
def need(ok,message):
    if not ok:raise ValueError(message)
def interrupt(signum,frame):raise TimeoutError('Read-only probe exceeded 100 seconds')
def identity(path,limit):
    need(path.is_file(),'Required host file: '+str(path))
    size=path.stat().st_size
    need(0<size<=limit,'Bounded host-file identity: '+str(path))
    h=hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024),b''):h.update(block)
    need(path.stat().st_size==size,'File size stable while hashing')
    return dict(path=str(path),bytes=size,sha256=h.hexdigest(),symlink=path.is_symlink())
signal.signal(signal.SIGALRM,interrupt);signal.alarm(100)
result=dict(status='FAIL_VM_READ_ONLY_PROBE',schema='qeq-vm-read-only-inventory-v1',
    compiler_invocations=0,runtime_sessions=0,remote_file_writes=0,cleanup=False,
    guard_mutations=0,container_invocations=0,remote_probe_complete=False)
try:
    instance=P('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip()
    result['instance_id']=instance
    need(instance=='i-05427334d0e0bf830' and os.getuid()==1000,'Pinned VM and ordinary ubuntu UID')
    result['uid']=os.getuid()
    guard=P('/opt/waferqeq-vm-guard/v1/guard.py')
    need(not guard.is_symlink(),'Installed guard must not be a link')
    result['guard_identity']=identity(guard,1024*1024)
    need(result['guard_identity']['sha256']=='bff325b489fb89b08be88da4b1449e1fc4e8952556f77cfa5fcff39e49d7dc83',
         'Exact installed guard')
    # The installed guard opens this existing lock file even for dry-run. It
    # must already exist so this invocation cannot create it.
    # Its parent is root-owned mode 0700, so an ubuntu Path.exists check is
    # invalid. A privileged test observes this one already-installed file only.
    subprocess.run(['sudo','-n','/usr/bin/test','-f','/var/lib/waferqeq-vm-guard/state.lock'],
                   check=True,timeout=10)
    guard_status=json.loads(subprocess.check_output(
        ['sudo','-n','/usr/bin/python3','-B',str(guard),'--dry-run','status'],timeout=20))
    need(guard_status['dry_run'] is True and guard_status['would_request_poweroff'] is False,
         'Read-only guard observation, no poweroff request')
    result['guard']=guard_status
    result['guard_note']='busy may include this inventory Python process; dry-run does not persist reboot normalization'
    memory={line.split(':')[0]:int(line.split()[1])*1024
            for line in P('/proc/meminfo').read_text().splitlines()
            if line.startswith(('MemTotal:','MemAvailable:','SwapTotal:','SwapFree:'))}
    need('MemAvailable' in memory and 'MemTotal' in memory,'Memory observation available')
    result['memory_bytes']=memory
    result['disk_bytes']={}
    for path in ('/','/home/ubuntu'):
        usage=shutil.disk_usage(path)
        result['disk_bytes'][path]=dict(total=usage.total,used=usage.used,free=usage.free,
                                       device_id=os.stat(path).st_dev)
    sdk=P('/home/ubuntu/software/cerebras/sdk/cs_sdk')
    need(sdk.is_dir(),'Expected installed SDK directory')
    helper=sdk/'cs_python'
    image=sdk/'sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif'
    result['sdk_helper']=identity(helper,4*1024**2)
    need(result['sdk_helper']['sha256']=='62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6',
         'Exact SDK host helper')
    result['sdk_image']=identity(image,16*1024**3)
    need(result['sdk_image']['sha256']=='4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a',
         'Exact SDK image')
    result['host_paths']=dict(sdk=str(sdk),python='/usr/bin/python3',sdk_helper=str(helper),sdk_image=str(image))
    result['frontend']=dict(path='/cb/toolchains/cslang/rel-sdk-2.10.0/202604012315-1813-1394a6ea/bin/cslc',
        scope='historically qualified path inside the exact authenticated SDK image',
        fresh_in_container_existence_check=False,frontend_executed=False)
    result['status']='PASS_VM_READ_ONLY_PROBE'
except BaseException as exc:
    result['error']=repr(exc)
finally:
    signal.alarm(0)
    result['remote_probe_complete']=True
    print(json.dumps(result,sort_keys=True,allow_nan=False),flush=True)
