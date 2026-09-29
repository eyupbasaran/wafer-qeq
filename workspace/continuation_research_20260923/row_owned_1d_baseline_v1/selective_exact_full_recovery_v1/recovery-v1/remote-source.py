namespace='/home/ubuntu/qeq-row-owned1d-selective-exact-full-20260923-runtime-v1'
job='qeq-row-owned1d-selective-exact-full-runtime-v1-20260923'
wait_seconds=7200
transfer_seconds=600
expected_package={'bytes': 151922, 'sha256': 'abf4c2797b84d75a8e961aaa0859b6f12663d0a39ad7f3fbd9909008736276df'}
publication_deadline_epoch=1790143495.815589

import base64,hashlib,io,json,os,pathlib,re,signal,stat,tarfile,time
P=pathlib.Path
MAX_FILES=4096
MAX_BYTES=512*1024*1024
MAX_COMPRESSED=192*1024*1024
MAX_MANIFEST=2*1024*1024

def need(ok,label):
    if not bool(ok):raise ValueError(label)

def item(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())

def safe_name(name):
    need(isinstance(name,str) and name and name!='.','Nonempty receipt path')
    p=pathlib.PurePosixPath(name)
    need(not p.is_absolute() and '..' not in p.parts and '\\' not in name and ':' not in name
         and p.as_posix()==name,'Canonical receipt path')
    return p

def regular(root,name,limit):
    parts=safe_name(name).parts;p=root
    for part in parts:
        p=p/part;need(not p.is_symlink(),'No receipt path symlink')
    info=p.stat()
    need(stat.S_ISREG(info.st_mode) and info.st_uid==1000 and info.st_size<=limit,'Bounded existing owned regular file')
    raw=p.read_bytes();need(len(raw)==info.st_size,'Stable file size during read')
    return raw

def validate_manifest(record,job):
    need(record['job']==job and type(record['returncode']) is int and record['returncode'] in (0,2)
         and record['guard_phase']=='awaiting_results' and record['shutdown_armed'] is False,'Existing terminal receipt identity')
    files=record['files'];excluded=record['excluded_temporary_files']
    need(isinstance(files,dict) and isinstance(excluded,dict) and len(files)<=MAX_FILES
         and not set(files)&set(excluded) and 'retrieval-manifest.json' not in files,'Closed bounded existing receipt')
    total=0
    for name,entry in files.items():
        safe_name(name)
        need(type(entry['bytes']) is int and 0<=entry['bytes']<=MAX_BYTES
             and isinstance(entry['sha256'],str) and re.fullmatch('[0-9a-f]{64}',entry['sha256']), 'Valid existing file identity')
        total+=entry['bytes']
    need(total<=MAX_BYTES and {'operation.json','package-manifest.json'}<=set(files),'Bounded complete recorded evidence')
    for name in excluded:
        path=safe_name(name)
        need(name.startswith('tmp/') or any('simfab_traces' in part for part in path.parts),'Only original temporary exclusions')
    return files

def wait_receipt(root,wait_seconds):
    end=time.monotonic()+min(wait_seconds,max(0,publication_deadline_epoch-time.time()))
    next_progress=0;seen_partial=False;previous=None
    while True:
        receipt=root/'retrieval-manifest.json'
        if receipt.exists():
            raw=regular(root,'retrieval-manifest.json',MAX_MANIFEST)
            try:record=json.loads(raw)
            except json.JSONDecodeError:seen_partial=True;previous=None
            else:
                if previous==raw:return raw,record
                previous=raw
        now=time.monotonic()
        if now>=end:
            print('RECOVERY_TIMEOUT '+json.dumps(dict(receipt_published=False,partial_json_observed=seen_partial,
                remote_writes=0,new_runtime_sessions=0)),flush=True)
            raise TimeoutError('Original bootstrap did not publish a complete receipt within observation bound')
        if now>=next_progress:
            print('RECOVERY_WAIT '+json.dumps(dict(remaining_seconds=round(end-now,3),receipt_complete=False,
                remote_writes=0,new_runtime_sessions=0)),flush=True);next_progress=now+60
        time.sleep(min(1 if previous is not None else 5,max(0,end-now)))

def main():
    remaining=min(wait_seconds,max(0,publication_deadline_epoch-time.time()))
    signal.alarm(max(1,int(remaining+transfer_seconds)))
    need(os.getuid()==1000,'Read-only Ubuntu identity')
    need(P('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip()=='i-05427334d0e0bf830','Exact original VM')
    root=P(namespace)
    need(root==P('/home/ubuntu/qeq-row-owned1d-selective-exact-full-20260923-runtime-v1') and root.is_dir()
         and not root.is_symlink() and root.stat().st_uid==1000 and stat.S_IMODE(root.stat().st_mode)==0o700,
         'Only the existing original namespace')
    package=regular(root,'package-manifest.json',MAX_MANIFEST)
    need(item(package)==expected_package,'Existing exact original package')
    receipt_raw,record=wait_receipt(root,wait_seconds)
    files=validate_manifest(record,job)
    need(files['package-manifest.json']==expected_package,'Existing receipt retains original package')
    # Observe the closed non-temporary inventory. Never read excluded trace payloads.
    actual=set()
    for path in root.rglob('*'):
        need(not path.is_symlink(),'No existing namespace symlink')
        if path.is_file():
            name=path.relative_to(root).as_posix()
            temporary=name.startswith('tmp/') or any('simfab_traces' in p for p in pathlib.PurePosixPath(name).parts)
            if not temporary:actual.add(name)
    need(actual==set(files)|{'retrieval-manifest.json'},'Exact existing non-temporary inventory')
    # The archive is produced only in memory; no remote directory or file is created.
    buffer=io.BytesIO()
    with tarfile.open(fileobj=buffer,mode='w:gz') as archive:
        for name in sorted(files):
            raw=regular(root,name,MAX_BYTES);need(item(raw)==files[name],'Stable receipt-bound existing bytes '+name)
            entry=tarfile.TarInfo(name);entry.size=len(raw);entry.mode=0o400
            archive.addfile(entry,io.BytesIO(raw))
        # A separate post-read pass detects mutation after any archived file was read.
        for name in sorted(files):
            need(item(regular(root,name,MAX_BYTES))==files[name],'Post-archive unchanged existing bytes '+name)
        need(regular(root,'retrieval-manifest.json',MAX_MANIFEST)==receipt_raw,'Original receipt unchanged during retrieval')
        entry=tarfile.TarInfo('retrieval-manifest.json');entry.size=len(receipt_raw);entry.mode=0o400
        archive.addfile(entry,io.BytesIO(receipt_raw))
    raw=buffer.getvalue();need(len(raw)<=MAX_COMPRESSED,'Bounded in-memory return archive')
    print('RECOVERY_EVIDENCE '+json.dumps(dict(**item(raw),base64=base64.b64encode(raw).decode())),flush=True)
    print('RECOVERY_COMPLETE '+json.dumps(dict(job=job,returncode=record['returncode'],receipt_sha256=item(receipt_raw)['sha256'],
        guard_phase='awaiting_results',shutdown_armed=False,remote_writes=0,new_runtime_sessions=0,acknowledged=False)),flush=True)

if __name__=='__main__':main()
