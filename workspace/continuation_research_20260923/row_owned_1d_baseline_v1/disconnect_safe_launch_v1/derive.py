"""Source-only adapter: detach an admitted, bounded operation from SSH streams.

No launch command or source generation runs on import. Callers must separately
review/package the returned sources and perform their existing predecessor gates.
"""
import ast
import hashlib
import json
import re

DEADLINE_ISO = '2026-09-23T10:00:00+03:00'
DEADLINE_UTC = '2026-09-23T07:00:00+00:00'
DEADLINE_EPOCH = 1790146800
TRANSPORT_FILES = (
    '.transport/launch-intent.json', '.transport/bootstrap-owner.json',
    '.transport/bootstrap.stdout', '.transport/bootstrap.stderr',
)


def need(ok, label):
    if not ok:
        raise ValueError(label)


def once(text, old, new):
    need(text.count(old) == 1, 'One exact adapter anchor: ' + old[:90])
    return text.replace(old, new, 1)


def contract(original_bootstrap, kind, outer_seconds):
    need(kind in ('compile', 'runtime'), 'One compile or runtime operation')
    need(type(outer_seconds) is int and 60 <= outer_seconds <= 7200,
         'Explicit bounded outer wait')
    need(isinstance(original_bootstrap, str), 'Unembedded reviewed bootstrap source')
    ast.parse(original_bootstrap)
    return dict(schema='disconnect-safe-namespace-transport-v1', kind=kind,
                deadline_iso=DEADLINE_ISO, deadline_utc=DEADLINE_UTC,
                deadline_epoch=DEADLINE_EPOCH, outer_seconds=outer_seconds,
                publication_margin_seconds=180,
                publication_absolute_alarm=True,
                original_bootstrap_sha256=hashlib.sha256(original_bootstrap.encode()).hexdigest(),
                initial_transport_files=list(TRANSPORT_FILES),
                transport_log_limit_bytes=8 * 1024**2,
                automatic_retry=False, acknowledge_guard=False, arm_shutdown=False)


# This runs only after the unchanged guard.begin and exact package extraction.
# The parent reports process creation, not successful operation admission/readback.
DETACH = r'''
transport_dir=root/'.transport'
transport_dir.mkdir(mode=0o700)
launch_intent=dict(schema='detached-launch-intent-v1',job=job,namespace=namespace,
    package_sha256=package_sha,package_manifest_sha256=digest(root/'package-manifest.json'),
    contract=DETACHED_CONTRACT,automatic_retry=False,acknowledge_guard=False,arm_shutdown=False)
with (transport_dir/'launch-intent.json').open('x') as f:
    json.dump(launch_intent,f,indent=2,allow_nan=False)
(transport_dir/'launch-intent.json').chmod(0o400)
# Ignore session HUP before fork; the child creates a new session and replaces all
# three standard descriptors before starting the unchanged operation supervisor.
signal.signal(signal.SIGHUP,signal.SIG_IGN)
pid=os.fork()
if pid:
    try:
        print('DETACHED '+json.dumps(dict(status='PASS_DETACHED_PROCESS_CREATED_ONLY',
            job=job,namespace=namespace,pid=pid,deadline_epoch=deadline_epoch,
            launch_intent_sha256=digest(transport_dir/'launch-intent.json'),
            operation_complete=False,evidence_retrieved=False,automatic_retry=False)),flush=True)
        os._exit(0)
    except BaseException:
        # Child may already exist. A transport failure authorizes observation only.
        os._exit(2)
os.setsid()
devnull=os.open(os.devnull,os.O_RDONLY)
os.dup2(devnull,0);os.close(devnull)
for fd,name in ((1,'bootstrap.stdout'),(2,'bootstrap.stderr')):
    localfd=os.open(str(transport_dir/name),os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    os.dup2(localfd,fd);os.close(localfd)
need(os.fstat(1).st_uid==os.getuid() and stat.S_ISREG(os.fstat(1).st_mode)
     and os.fstat(2).st_uid==os.getuid() and stat.S_ISREG(os.fstat(2).st_mode),
     'Detached stdout/stderr are namespace-local regular files')
procstat=P('/proc/self/stat').read_text()
owner=dict(pid=os.getpid(),pgid=os.getpgrp(),sid=os.getsid(0),
    start_ticks=int(procstat[procstat.rfind(')')+2:].split()[19]),role='detached-bootstrap')
need(owner['pid']==owner['pgid']==owner['sid'],'Independent detached session')
with (transport_dir/'bootstrap-owner.json').open('x') as f:
    json.dump(owner,f,indent=2,allow_nan=False)
(transport_dir/'bootstrap-owner.json').chmod(0o400)
'''


SEAL = r'''
# The unchanged child/custody checks and guard.finish have completed. Stop all
# writes to these files before their identities enter the receipt. No EVIDENCE
# frame is printed by this process; a separate collector reads the receipt later.
def publication_deadline(signum,frame):
    raise TimeoutError('Absolute 10AM Istanbul receipt-publication deadline')
remaining=deadline_epoch-time.time()
need(remaining>0,'Receipt publication starts before the absolute deadline')
signal.signal(signal.SIGALRM,publication_deadline)
signal.setitimer(signal.ITIMER_REAL,remaining)
sys.stdout.flush();sys.stderr.flush()
devnull=os.open(os.devnull,os.O_WRONLY)
os.dup2(devnull,1);os.dup2(devnull,2);os.close(devnull)
for name in ('bootstrap.stdout','bootstrap.stderr'):
    p=transport_dir/name
    need(p.stat().st_size<=DETACHED_CONTRACT['transport_log_limit_bytes'],'Bounded transport log')
    p.chmod(0o400)
with (transport_dir/'publication.json').open('x') as f:
    json.dump(dict(status='OPERATION_TERMINATED_RECEIPT_PENDING',job=job,returncode=rc,
        deadline_epoch=deadline_epoch,guard_phase='awaiting_results',
        shutdown_armed=False,automatic_retry=False),f,indent=2,allow_nan=False)
(transport_dir/'publication.json').chmod(0o400)
'''


def derive_bootstrap(original, kind, outer_seconds):
    """Return source and contract; perform no I/O, package creation or launch."""
    c = contract(original, kind, outer_seconds)
    marker = "print('REGISTERED '+job,flush=True)"
    need(original.count(marker) == 1, 'One pre-operation registration print')
    need(original.count("paths=[root/name for name in files]+[root/'retrieval-manifest.json']") == 1,
         'One old archive/SSH return tail')
    need(original.count('child=subprocess.Popen(') == 1, 'Exactly one operation supervisor spawn')
    need('child.wait(timeout=' + str(outer_seconds) + ')' in original, 'Unchanged outer wait')
    prefix, tail = original.split(marker)
    tail = tail.split("paths=[root/name for name in files]+[root/'retrieval-manifest.json']")[0]
    need("subprocess.run(guard+['finish'" in tail, 'Original guard.finish retained')
    need(tail.count('files={};excluded={}') == 1, 'One receipt inventory')
    tail = once(tail, 'files={};excluded={}', SEAL + '\nfiles={};excluded={}')
    # Parseable publication is still checked twice by a later read-only retriever.
    # This does not manufacture a receipt after a failed/unresolved supervisor.
    failure = r'''
except BaseException as exc:
    try:
        with (transport_dir/'bootstrap-failure.json').open('x') as f:
            json.dump(dict(status='FAIL_DETACHED_BOOTSTRAP',error=repr(exc),
                receipt_present=(root/'retrieval-manifest.json').exists(),
                receipt_completion_not_assumed=True,automatic_retry=False,
                guard_unmodified_by_failure_handler=True),f,indent=2,allow_nan=False)
    except BaseException:
        pass
    os._exit(2)
signal.setitimer(signal.ITIMER_REAL,0)
os._exit(0)
'''
    header = 'import signal\nDETACHED_CONTRACT=' + repr(c) + '\n'
    # Place clock admission before original guard.begin/namespace writes.
    clock_anchor = "root=P(namespace)"
    prefix = once(prefix, clock_anchor, clock_anchor + "\n" +
        "need(deadline_epoch==DETACHED_CONTRACT['deadline_epoch'],'Exact 10AM Istanbul deadline')\n" +
        "need(time.time()+DETACHED_CONTRACT['outer_seconds']+DETACHED_CONTRACT['publication_margin_seconds']<deadline_epoch,'Entire bounded operation fits before 10AM Istanbul')\n")
    # Bind the package manifest to the exact new transport contract before fork.
    prefix += "\nneed(json.loads((root/'package-manifest.json').read_text()).get('transport_contract')==DETACHED_CONTRACT,'Exact packaged detached transport contract')\n"
    # A failure during setsid/stdio/owner setup must be recorded too. The parent
    # branch never enters this handler and cannot restart the detached child.
    parent_detach, child_detach = DETACH.split('os.setsid()', 1)
    protected = 'os.setsid()' + child_detach + tail
    source = header + prefix + parent_detach + '\ntry:\n' + ''.join(
        '    ' + line if line.strip() else line for line in protected.splitlines(True)) + failure
    ast.parse(source)
    return source, c


REMOTE_HELPER = r'''
def detached_initial_transport(root,manifest):
    """Admit exactly four new transport artifacts, never an arbitrary directory."""
    import stat
    c=manifest.get('transport_contract')
    need(c==DETACHED_CONTRACT and manifest['deadline_epoch']==c['deadline_epoch'],
         'Exact source-bound detached transport contract')
    d=root/'.transport'
    need(d.is_dir() and not d.is_symlink() and d.stat().st_uid==os.getuid()
         and stat.S_IMODE(d.stat().st_mode)==0o700,'Private exact transport directory')
    paths={p.relative_to(root).as_posix():p for p in d.rglob('*') if p.is_file()}
    need(set(paths)==set(c['initial_transport_files']),'Closed four-file transport inventory')
    for name,p in paths.items():
        need(not p.is_symlink() and stat.S_ISREG(p.stat().st_mode) and p.stat().st_uid==os.getuid(),
             'Regular owned transport artifact '+name)
        mode=0o600 if name.endswith(('.stdout','.stderr')) else 0o400
        need(stat.S_IMODE(p.stat().st_mode)==mode,'Exact initial transport mode '+name)
        limit=c['transport_log_limit_bytes'] if name.endswith(('.stdout','.stderr')) else 8192
        need(p.stat().st_size<=limit,'Bounded transport artifact '+name)
    intent=json.loads(paths['.transport/launch-intent.json'].read_text())
    owner=json.loads(paths['.transport/bootstrap-owner.json'].read_text())
    need(intent['schema']=='detached-launch-intent-v1' and intent['job']==JOB
         and intent['namespace']==str(root) and intent['contract']==c
         and intent['package_manifest_sha256']==hashlib.sha256((root/'package-manifest.json').read_bytes()).hexdigest()
         and intent['automatic_retry'] is False and intent['acknowledge_guard'] is False
         and intent['arm_shutdown'] is False,'Detached launch intent binding')
    need(owner['role']=='detached-bootstrap' and type(owner['pid']) is int
         and owner['pid']==owner['pgid']==owner['sid'] and owner['pid']>1
         and type(owner['start_ticks']) is int and owner['start_ticks']>0,'Detached process identity')
    need(os.getppid()==owner['pid'] and os.getsid(owner['pid'])==owner['sid'],
         'Operation is the direct child of the detached bootstrap')
    raw=(root.__class__('/proc')/str(owner['pid'])/'stat').read_text()
    need(int(raw[raw.rfind(')')+2:].split()[19])==owner['start_ticks'],'Exact live bootstrap start ticks')
    return set(paths)

'''


def derive_remote(original, c):
    """Change only initial inventory admission; leave science/watchdogs intact."""
    need(c['schema']=='disconnect-safe-namespace-transport-v1', 'Reviewed transport contract')
    ast.parse(original)
    if "need(set(paths) == set(manifest['files']) | {'package-manifest.json'}, 'Closed initial inventory')" in original:
        need(c['kind']=='runtime','Runtime source has runtime transport contract')
        before = "need(set(paths) == set(manifest['files']) | {'package-manifest.json'}, 'Closed initial inventory')"
        after = "transport_files=detached_initial_transport(ROOT,manifest)\n        need(set(paths) == set(manifest['files']) | {'package-manifest.json'} | transport_files, 'Closed initial inventory with exact detached transport')"
    else:
        need(c['kind']=='compile','Compile source has compile transport contract')
        before = "need(set(actual)==set(manifest['files'])|{'package-manifest.json'},'Closed package inventory')"
        after = "transport_files=detached_initial_transport(ROOT,manifest)\n        need(set(actual)==set(manifest['files'])|{'package-manifest.json'}|transport_files,'Closed package inventory with exact detached transport')"
    source = once(original, before, after)
    # Insert after imports, immediately before the original main entry function.
    source = once(source, 'def main():', 'DETACHED_CONTRACT=' + repr(c) + '\n\n' + REMOTE_HELPER + '\ndef main():')
    ast.parse(source)
    return source
