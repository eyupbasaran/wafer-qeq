"""One isolated CPU partition screen; no compiler, simulator, solver or retries."""
import datetime,hashlib,io,json,os,shutil,signal,stat,subprocess,time,zipfile
from pathlib import Path,PurePosixPath

ROOT=Path(__file__).resolve().parent
SDK=Path('/home/ubuntu/software/cerebras/sdk/cs_sdk')
IMAGE=SDK/'sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif'
DEADLINE=datetime.datetime(2026,9,10,5,0,tzinfo=datetime.timezone.utc).timestamp()
CAP=2*1024**3

def sha(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''):h.update(b)
    return h.hexdigest()

def write(name,data):
    with (ROOT/name).open('x') as f:json.dump(data,f,indent=2,allow_nan=False)

def group_rss(pgid):
    total=0;pids=[]
    for entry in Path('/proc').iterdir():
        if not entry.name.isdecimal():continue
        try:
            s=(entry/'stat').read_text();tail=s[s.rfind(')')+2:].split()
            if int(tail[2])!=pgid:continue
            pages=int(tail[21]);total+=max(pages,0)*os.sysconf('SC_PAGE_SIZE')
            if tail[0]!='Z':pids.append(int(entry.name))
        except (FileNotFoundError,ProcessLookupError):pass
    return total,pids

def output_bytes():
    total=0
    for p in ROOT.rglob('*'):
        if p.is_symlink():raise ValueError('Unexpected namespace symlink')
        if p.is_file():total+=p.stat().st_size
    return total

def terminate_owned_group(p):
    # The group can survive its leader. Signal it even after poll() reports exit.
    # poll() reaps our direct child; orphan zombies have no running work/RSS and
    # are left to their parent/subreaper, never mistaken for living descendants.
    errors=[]
    for sig in (signal.SIGTERM,signal.SIGKILL):
        try:os.killpg(p.pid,sig)
        except ProcessLookupError:pass
        except BaseException as exc:errors.append('signal: '+repr(exc))
        until=time.monotonic()+10
        while True:
            try:leader=p.poll();_,live=group_rss(p.pid)
            except BaseException as exc:
                errors.append('census: '+repr(exc))
                break # State is unknown: still escalate to SIGKILL below.
            if leader is not None and not live:
                if errors:raise RuntimeError('Owned group ended; cleanup errors: '+repr(errors))
                return
            if time.monotonic()>=until:break
            time.sleep(min(0.1,max(0,until-time.monotonic())))
    raise RuntimeError('Owned group not verified ended after bounded TERM/KILL: '+repr(errors))

def command(label,args,limit):
    begin=time.time();start=time.monotonic()
    if begin+limit+45>=DEADLINE:
        result=dict(status='NOT_STARTED_DEADLINE',wall_seconds=0.0)
        write('logs/'+label+'.status.json',result);return result
    result=dict(status='FAIL_PROCESS',timeout=False,memory_limit=False,output_limit=False,
                monitor_error=None,termination_error=None,owned_descendants_after_exit=[],peak_sampled_rss_bytes=0,
                peak_sampled_namespace_bytes=0,args=[str(a) for a in args],limit_seconds=limit)
    with (ROOT/'logs'/f'{label}.stdout').open('xb') as out,(ROOT/'logs'/f'{label}.stderr').open('xb') as err:
        p=subprocess.Popen([str(a) for a in args],cwd=ROOT,env=os.environ.copy(),
                           stdout=out,stderr=err,start_new_session=True)
        try:
            while True:
                rss,pids=group_rss(p.pid);size=output_bytes()
                result['peak_sampled_rss_bytes']=max(result['peak_sampled_rss_bytes'],rss)
                result['peak_sampled_namespace_bytes']=max(result['peak_sampled_namespace_bytes'],size)
                result['memory_limit']=rss>CAP;result['output_limit']=size>CAP
                result['timeout']=time.monotonic()-start>=limit
                if result['timeout'] or result['memory_limit'] or result['output_limit']:break
                try:p.wait(timeout=min(1,max(0.01,limit-(time.monotonic()-start))));break
                except subprocess.TimeoutExpired:pass
        except BaseException as exc:result['monitor_error']=repr(exc)
        finally:
            try:
                leader=p.poll();_,remaining=group_rss(p.pid)
                if leader is not None and remaining:result['owned_descendants_after_exit']=remaining
            except BaseException as exc:
                result['monitor_error']=repr(exc);remaining=[];leader=p.poll()
            guarded=any(result[k] for k in ('timeout','memory_limit','output_limit','monitor_error'))
            if guarded or leader is None or remaining:
                try:
                    terminate_owned_group(p)
                except BaseException as exc:result['termination_error']=repr(exc)
        result['returncode']=p.poll()
    result['wall_seconds']=time.monotonic()-start
    result['scope']='Bounded CPU orchestration duration; includes helper startup and checks, not device cycles'
    result['resource_limit_scope']='Sampled own-process-group RSS and fresh namespace bytes, not hard OS quotas'
    if result['returncode']==0 and not any(result[k] for k in ('timeout','memory_limit','output_limit','monitor_error','termination_error','owned_descendants_after_exit')):
        result['status']='PASS_PROCESS'
    write('logs/'+label+'.status.json',result);return result

def extract_dependency():
    software=json.loads((ROOT/'software-manifest.json').read_text())
    spec=software['wheel'];wheel=ROOT/spec['filename']
    assert wheel.stat().st_size==spec['bytes'] and sha(wheel)==spec['sha256']
    with zipfile.ZipFile(wheel) as z:
        infos=z.infolist();names=[i.filename for i in infos if not i.is_dir()]
        assert len(names)==len(set(names)) and set(names)==set(software['files'])
        for i in infos:
            p=PurePosixPath(i.filename)
            assert not p.is_absolute() and '..' not in p.parts and '\\' not in i.filename
            assert not stat.S_ISLNK(i.external_attr>>16)
        contents={name:z.read(name) for name in names}
    for name,b in contents.items():
        assert software['files'][name]==dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
    deps=ROOT/'deps';deps.mkdir(mode=0o700)
    for name,b in sorted(contents.items()):
        path=deps/name;path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('xb') as f:f.write(b)
    write('dependency-inventory.json',dict(files=software['files'],wheel=spec,
            scope='Namespace-local authenticated wheel extraction; no global install or network'))

def main():
    result=dict(status='FAIL_PREFLIGHT',source_cases_started=0,source_case_wall_seconds=0.0,
                source_case_budget_seconds=900,local_solver_budget_remaining_seconds=900,cases=[])
    try:
        assert ROOT.name=='qeq-standard-partition-screen-20260910-v2'
        assert time.time()+960<DEADLINE
        package=json.loads((ROOT/'package_manifest.json').read_text())
        for name,spec in package['files'].items():
            p=ROOT/name
            assert p.is_file() and not p.is_symlink() and p.stat().st_size==spec['bytes'] and sha(p)==spec['sha256'],name
        assert sha(IMAGE)=='4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a'
        assert sha(SDK/'cs_python')=='62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6'
        mem={s.split(':')[0]:int(s.split()[1])*1024 for s in Path('/proc/meminfo').read_text().splitlines() if s.startswith(('MemAvailable:','MemTotal:'))}
        free=shutil.disk_usage(ROOT).free
        write('resource-preflight.json',dict(memory_bytes=mem,disk_free_bytes=free))
        assert mem['MemAvailable']>=CAP and free>=CAP
        (ROOT/'logs').mkdir();(ROOT/'tmp').mkdir()
        extract_dependency()
        os.environ.update(TMPDIR=str(ROOT/'tmp'),APPTAINER_BINDPATH=f'{ROOT}:{ROOT}',
            SINGULARITY_BINDPATH=f'{ROOT}:{ROOT}',PYTHONPATH=str(ROOT/'deps'),
            PYTHONDONTWRITEBYTECODE='1',PYTHONNOUSERSITE='1',OPENBLAS_NUM_THREADS='1',
            OMP_NUM_THREADS='1',PATH=str(SDK)+os.pathsep+os.environ['PATH'])
        base=[SDK/'cs_python','-B',ROOT/'partition_case.py','--software-manifest',ROOT/'software-manifest.json']
        result['status']='FAIL_TINY_QUALIFICATION'
        tiny=command('tiny-qualification',base+['--tiny-qualification','--output',ROOT/'tiny-output'],30)
        if tiny['status']!='PASS_PROCESS':return
        q=json.loads((ROOT/'tiny-output/result.json').read_text())
        assert q['status']=='PASS_TINY_QUALIFICATION'
        manifest=json.loads((ROOT/'graph-manifest.json').read_text());cases=manifest['cases']
        assert len(cases)==6 and len({c['case_id'] for c in cases})==6
        (ROOT/'case-output').mkdir()
        for case in cases:
            name=case['case_id'];assert name.replace('_','').replace('-','').isalnum()
            if result['source_case_wall_seconds']+120>900:
                result['status']='STOPPED_SHARED_SOURCE_CASE_BUDGET';return
            result['source_cases_started']+=1;result['status']='FAIL_SOURCE_CASE'
            c=command(name,base+['--manifest',ROOT/'graph-manifest.json','--graph',ROOT/'graph.npz',
                        '--case-id',name,'--output',ROOT/'case-output'/name],120)
            result['source_case_wall_seconds']+=c['wall_seconds']
            result['local_solver_budget_remaining_seconds']=max(0,900-result['source_case_wall_seconds'])
            entry=dict(case_id=name,process=c);result['cases'].append(entry)
            if c['status']!='PASS_PROCESS':return
            answer=json.loads((ROOT/'case-output'/name/'result.json').read_text())
            assert answer['status'] in ('PASS_PARTITION_CASE','CARDINALITY_INELIGIBLE') and answer['objective_match'] is True
            entry['status']=answer['status']
        result['status']='PASS_FIXED_PARTITION_SCREEN'
    except BaseException as exc:result['error']=repr(exc)
    finally:write('operation.json',result)

def request_termination(signum,frame):
    # Let an outer TERM unwind command()'s finally and stop its separate group.
    raise RuntimeError('Outer watchdog requested bounded operation termination')

if __name__=='__main__':
    signal.signal(signal.SIGTERM,request_termination)
    main()
