# Local derivative: only adds a conflict-probe hook; termination stays owned-group-only.
import hashlib,json,os,signal,subprocess,time
from pathlib import Path
ROOT=Path(__file__).resolve().parent

def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as handle:
        for block in iter(lambda: handle.read(4 * 1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def write(name, value, root=None):
    with ((ROOT if root is None else Path(root)) / name).open('x', encoding='utf8') as handle:
        json.dump(value, handle, indent=2, allow_nan=False)


def process_start_ticks(pid):
    text = (Path('/proc') / str(pid) / 'stat').read_text()
    return int(text[text.rfind(')') + 2:].split()[19])


def group_state(pgid):
    live = []
    rss = 0
    for entry in Path('/proc').iterdir():
        if not entry.name.isdecimal():
            continue
        try:
            text = (entry / 'stat').read_text()
            fields = text[text.rfind(')') + 2:].split()
            if int(fields[2]) == pgid:
                rss += max(int(fields[21]), 0) * os.sysconf('SC_PAGE_SIZE')
                if fields[0] != 'Z':
                    live.append(int(entry.name))
        except (FileNotFoundError, ProcessLookupError):
            pass
    return rss, live


def terminate_group(pgid, process=None, owner_start_ticks=None):
    """Bounded TERM/KILL only while the pinned process-group leader exists.

    A live orphan group without a verifiable leader remains unresolved; do not
    infer ownership from a reused numeric PGID or signal an unproven group.
    """
    result = dict(pgid=pgid, known_terminated=False, errors=[], signals=[])
    for sig, seconds in ((signal.SIGTERM, 10), (signal.SIGKILL, 10)):
        try:
            _, live = group_state(pgid)
            if not live:
                result['known_terminated'] = process is None or process.poll() is not None
                return result
            if owner_start_ticks is None or process_start_ticks(pgid) != owner_start_ticks:
                result['errors'].append('ownership: missing or changed pinned group leader')
                return result
        except BaseException as exc:
            result['errors'].append('ownership: ' + repr(exc))
            return result
        try:
            os.killpg(pgid, sig)
            result['signals'].append(int(sig))
        except ProcessLookupError:
            pass
        except BaseException as exc:
            result['errors'].append('signal: ' + repr(exc))
        until = time.monotonic() + seconds
        while True:
            try:
                leader_done = process is None or process.poll() is not None
                _, live = group_state(pgid)
                if leader_done and not live:
                    result['known_terminated'] = True
                    return result
            except BaseException as exc:
                result['errors'].append('census: ' + repr(exc))
                break
            remaining = until - time.monotonic()
            if remaining <= 0:
                break
            time.sleep(min(0.1, remaining))
    if process is not None:
        try:
            process.wait(timeout=1)
        except BaseException as exc:
            result['errors'].append('bounded_reap: ' + repr(exc))
    return result


def trace_inventory(root):
    root = Path(root)
    paths = sorted(root.rglob('*'))
    entries = []
    for p in paths:
        rel = p.relative_to(root)
        if any('simfab_traces' in part for part in rel.parts) and p.is_file():
            require(not p.is_symlink(), 'No trace symlink')
            entries.append(dict(path=rel.as_posix(), bytes=p.stat().st_size))
    return dict(files=entries, total_bytes=sum(e['bytes'] for e in entries))


def command(label, args, limit, cwd, gate):
    started = time.monotonic()
    record = dict(status='NOT_STARTED', args=[str(a) for a in args], returncode=None,
                  timeout=False, trace_limit_exceeded=False, simlog_limit_exceeded=False,
                  monitor_error=None, termination=None, spawn_error=None, shared_host_conflict=None,
                  descendants_after_leader_exit=[], known_terminated=False)
    p = None
    owner_start_ticks = None
    try:
        require(time.time() + limit + 45 < gate['deadline_epoch'], 'Command deadline margin')
        with (ROOT / 'logs' / (label + '.stdout')).open('xb') as out, (ROOT / 'logs' / (label + '.stderr')).open('xb') as err:
            p = subprocess.Popen(record['args'], cwd=cwd, env=os.environ.copy(), stdout=out,
                                 stderr=err, start_new_session=True)
            record['status'] = 'STARTED'
            owner_start_ticks = process_start_ticks(p.pid)
            write('logs/' + label + '.owner.json', dict(pid=p.pid, pgid=p.pid,
                  start_ticks=owner_start_ticks, role=label))
            deadline = time.monotonic() + limit
            while True:
                if gate.get('conflict_probe') is not None:
                    record['shared_host_conflict'] = gate['conflict_probe'](p.pid)
                    if record['shared_host_conflict'] is not None:
                        break
                if label == 'runtime':
                    traces = trace_inventory(ROOT)
                    record['trace_limit_exceeded'] = traces['total_bytes'] > gate['trace_limit_bytes']
                    simlog = ROOT / 'sim.log'
                    record['simlog_limit_exceeded'] = simlog.exists() and simlog.stat().st_size > 1024 * 1024
                if record['trace_limit_exceeded'] or record['simlog_limit_exceeded']:
                    break
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    record['timeout'] = True
                    break
                try:
                    p.wait(timeout=min(1, remaining))
                    break
                except subprocess.TimeoutExpired:
                    pass
    except BaseException as exc:
        record['spawn_error' if p is None else 'monitor_error'] = repr(exc)
    finally:
        if p is not None:
            try:
                leader = p.poll()
                _, live = group_state(p.pid)
                if leader is not None and live:
                    record['descendants_after_leader_exit'] = live
                if leader is None or live or record['monitor_error'] is not None:
                    record['termination'] = terminate_group(p.pid, p, owner_start_ticks)
                _, remaining = group_state(p.pid)
                record['returncode'] = p.poll()
                record['known_terminated'] = record['returncode'] is not None and not remaining
            except BaseException as exc:
                record['monitor_error'] = repr(exc)
                record['termination'] = terminate_group(p.pid, p, owner_start_ticks)
                record['returncode'] = p.poll()
                record['known_terminated'] = record['termination']['known_terminated']
        record['wall_seconds'] = time.monotonic() - started
        record['scope'] = 'Orchestration duration, not device performance; sampled trace cutoff may overshoot during shutdown'
        passed = (record['returncode'] == 0 and record['known_terminated']
                  and not any(record[k] for k in ('timeout', 'trace_limit_exceeded',
                         'simlog_limit_exceeded', 'monitor_error', 'spawn_error', 'descendants_after_leader_exit', 'shared_host_conflict'))
                  and record['termination'] is None)
        record['status'] = 'PASS_COMMAND' if passed else 'FAIL_COMMAND'
        write('logs/' + label + '.status.json', record)
    return passed

