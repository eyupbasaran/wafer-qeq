
import datetime,json,os,pathlib,signal,stat
P=pathlib.Path
TAIL=16*1024
def need(ok,message):
    if not ok:raise ValueError(message)
def tail_record(path):
    if not path.exists():
        need(not path.is_symlink(),'No dangling evidence symlink')
        return dict(exists=False)
    before=path.lstat()
    need(stat.S_ISREG(before.st_mode) and before.st_uid==1000,'Owned regular evidence file')
    offset=max(0,before.st_size-TAIL)
    with path.open('rb') as stream:
        stream.seek(offset)
        raw=stream.read(min(TAIL,before.st_size-offset))
    after=path.lstat()
    return dict(exists=True,size_before=before.st_size,size_after=after.st_size,
        tail_offset=offset,tail_bytes=len(raw),tail_utf8=raw.decode('utf8',errors='replace'),
        observed_stable=before.st_size==after.st_size and before.st_mtime_ns==after.st_mtime_ns
                        and before.st_ino==after.st_ino)
signal.alarm(20)
need(os.getuid()==1000,'Ordinary ubuntu UID')
need(P('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip()=='i-05427334d0e0bf830','Pinned VM instance')
root=P('/home/ubuntu/qeq-resident-pcg-grid50x30-20260916-runtime-v1')
need(root.is_dir() and not root.is_symlink() and root.stat().st_uid==1000,'Exact active runtime namespace')
for name in ('logs','output'):
    path=root/name
    need(not path.is_symlink(),'No evidence directory symlink')
    if path.exists():need(path.is_dir() and path.stat().st_uid==1000,'Owned evidence directory')
records={name:tail_record(root/name) for name in ('logs/runtime.stderr','logs/runtime.status.json','output/result.json')}
signal.alarm(0)
print(json.dumps(dict(status='PASS_READ_ONLY_RUNTIME_OBSERVATION',job='resident-grid50x30-runtime-v1-20260916',
    namespace=str(root),utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),files=records,
    maximum_tail_bytes_per_file=TAIL,remote_writes=0,guard_operations=0,runtime_calls=0,compiler_calls=0,
    scope='Single file observation; active logs may grow and absence is not a failure verdict.')))
