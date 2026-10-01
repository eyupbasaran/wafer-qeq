"""Bounded complete local restoration and isolated original-checker replay."""
from pathlib import Path
import argparse,hashlib,json,os,runpy,shutil,sys,time,zipfile
HERE=Path(__file__).resolve().parent;WORK=HERE.parent
PUB=WORK/'lattice_solver_publication_20261001_v1'
ARCHIVE=PUB/'QEq_LATTICE_EXACT_FILTER_AND_SOLVER_20261001_CAS.zip'
DEST=HERE/'restored';ROOT=DEST/'workspace'
EXPECTED='5e45caf309e1e15302beeaca8af7c8679cb9dd74368c809b638b8de7e76a3b4e'
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def save(p,v):
    with Path(p).open('x',encoding='utf8') as f:json.dump(v,f,indent=2,allow_nan=False)
def restore():
    assert time.time()+1680<1790845200,'Full five-stage verification/publication/closure bound'
    assert not DEST.exists() and sha(ARCHIVE)==EXPECTED
    assert shutil.disk_usage(HERE).free>843825370+8*1024**3
    sys.argv=[str(PUB/'restore.py'),str(ARCHIVE),str(DEST)]
    runpy.run_path(str(PUB/'restore.py'),run_name='__main__')
    save(HERE/'RESTORE.json',dict(status='COMPLETE_ORIGINAL_RESTORE',archive_sha256=EXPECTED,new_science=False))
def custody():
    manifest=json.loads((DEST/'MANIFEST.json').read_bytes());pins=manifest['files'];count=size=0
    assert sha(DEST/'MANIFEST.json')=='a942a48779db5eaa022a93304eb102945e05b3efbdbcaacc48a0fdc107eac181'
    actual={p.relative_to(DEST).as_posix() for p in DEST.rglob('*') if p.is_file()}
    assert actual==set(pins)|{'MANIFEST.json'}
    for name,pin in pins.items():
        p=DEST/name;assert not p.is_symlink() and p.stat().st_size==pin['bytes'] and sha(p)==pin['sha256'];count+=1;size+=pin['bytes']
    assert count==9306 and size==843825370
    save(HERE/'CUSTODY.json',dict(status='PASS_ALL_RESTORED_BYTES',files=count,bytes=size,original_archive_sha256=EXPECTED,new_science=False))
    print('PASS_ALL_RESTORED_BYTES',count,size)
def isolated(mode):
    assert json.loads((HERE/'CUSTODY.json').read_bytes())['status']=='PASS_ALL_RESTORED_BYTES'
    study='lattice_solver_integration_20261001_v1' if mode=='reconcile' else 'lattice_exact_filter_20261001_v1'
    path=ROOT/study;sys.path[:]=[str(path)]+[p for p in sys.path if p and not Path(p).resolve().is_relative_to(WORK)]
    allowed={};violations=[];beg=time.monotonic()
    def guard(event,args):
        if event in ('subprocess.Popen','os.system','socket.connect'):raise PermissionError('No subprocess/network in restored replay')
        if event in ('os.mkdir','os.remove','os.rmdir','os.rename','os.chmod','os.utime'):
            for value in args[:2] if event=='os.rename' else args[:1]:
                if isinstance(value,(str,bytes,os.PathLike)) and Path(os.fsdecode(value)).resolve().is_relative_to(DEST):
                    raise PermissionError('Restored snapshot metadata is read-only')
        if event not in ('open','os.listdir','os.scandir') or not args or not isinstance(args[0],(str,bytes,os.PathLike)):return
        p=Path(os.fsdecode(args[0])).resolve()
        if p.is_relative_to(WORK) and not p.is_relative_to(HERE):
            violations.append(str(p));raise PermissionError('Original scientific workspace read forbidden: '+str(p))
        if p.is_relative_to(DEST) and event=='open':
            modearg=args[1] if len(args)>1 else None;flags=args[2] if len(args)>2 else 0
            writing=(isinstance(modearg,str) and any(c in modearg for c in 'wax+')) or (isinstance(flags,int) and bool(flags&(os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND)))
            if writing:raise PermissionError('Restored snapshot is read-only')
        if p.is_relative_to(DEST):allowed[p.relative_to(DEST).as_posix()]=True
        assert time.monotonic()-beg<170,'Replay internal wall bound'
    sys.addaudithook(guard)
    filename={'reconcile':'reconcile.py','component':'audit.py','qualification':'qualify.py'}[mode]
    target=path/filename;source=target.read_text();original_sha=sha(target)
    ns=dict(__name__='restored_replay',__file__=str(target),OUTPUT=HERE)
    if mode=='component':
        anchor="out=HERE/f'audit-p{part}-v1'";assert source.count(anchor)==1
        source=source.replace(anchor,"out=OUTPUT/f'component-p{part}'")
    exec(compile(source,str(target),'exec'),ns)
    if mode in ('reconcile','qualification'):
        expected='SUMMARY.json' if mode=='reconcile' else 'QUALIFICATION.json'
        def redirected(p,v):
            assert Path(p)==path/expected
            save(HERE/('REPLAY_'+expected),v)
        ns['save']=redirected;ns['main']()
    else:
        for part in range(4):assert ns['run'](part)==0
    assert not violations and sha(target)==original_sha
    save(HERE/('ACCESS_'+mode+'.json'),dict(status='PASS_RESTORED_ONLY_ACCESS',mode=mode,script_sha256=original_sha,output_redirection_only=True,original_workspace_reads=0,restored_paths_read=sorted(allowed),new_solves=0,new_H=0,wall_seconds=time.monotonic()-beg,scope='Python audit-hook access record on same installed runtime; not external replication or an OS sandbox'))
    print('PASS_RESTORED_ONLY_ACCESS',mode,len(allowed))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['restore','custody','reconcile','component','qualification']);a=p.parse_args()
    if a.mode=='restore':restore()
    elif a.mode=='custody':custody()
    else:isolated(a.mode)
