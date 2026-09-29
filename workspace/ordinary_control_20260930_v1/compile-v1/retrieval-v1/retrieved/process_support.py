"""ABI27 outer-only adaptation: bounded aggregate namespace-local simulator logs.

Scientific code and process lifetime semantics remain inherited. This helper
does not infer an SDK log location; every supported location is monitored.
"""
import hashlib,json,os,signal,stat,subprocess,time
from pathlib import Path
ROOT=Path(__file__).resolve().parent

class BootstrapTerminationDeadline(BaseException):
    """Shared bootstrap cleanup budget expired; propagate to its failure record."""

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


def terminate_group(pgid, process=None):
    """Bounded TERM/KILL plus census; never use an unbounded wait/reap."""
    result = dict(pgid=pgid, known_terminated=False, errors=[], signals=[])
    for sig, seconds in ((signal.SIGTERM, 10), (signal.SIGKILL, 10)):
        try:
            os.killpg(pgid, sig)
            result['signals'].append(int(sig))
        except ProcessLookupError:
            pass
        except BaseException as exc:
            if isinstance(exc, BootstrapTerminationDeadline):
                raise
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
                if isinstance(exc, BootstrapTerminationDeadline):
                    raise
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
            if isinstance(exc, BootstrapTerminationDeadline):
                raise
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


SIMLOG_LIMIT = 1024 * 1024
SIMLOG_PATHS = frozenset(('sim.log', 'scientific/sim.log', 'scientific/build/sim.log'))


def simulator_log_inventory(root):
    """Bounded discovery rejects unexpected log locations and linked directories."""
    root = Path(root)
    require(root.is_absolute(), 'Absolute simulator namespace')
    entries = []
    directories = count = 0
    def walk_error(error):
        raise error
    for folder, dirs, files in os.walk(root, topdown=True, followlinks=False, onerror=walk_error):
        directories += 1
        require(directories <= 8192, 'Bounded namespace directory census')
        base = Path(folder)
        info = base.lstat()
        require(stat.S_ISDIR(info.st_mode) and not stat.S_ISLNK(info.st_mode)
                and not getattr(info, 'st_file_attributes', 0) & 0x400, 'No linked namespace directory')
        count += len(dirs) + len(files)
        require(count <= 32768, 'Bounded namespace entry census')
        for name in dirs:
            item = (base/name).lstat()
            require(stat.S_ISDIR(item.st_mode) and not stat.S_ISLNK(item.st_mode)
                    and not getattr(item, 'st_file_attributes', 0) & 0x400, 'No linked namespace subdirectory')
            require(name != 'sim.log', 'Simulator log cannot be a directory')
        if 'sim.log' in files:
            path = base/'sim.log'
            rel = path.relative_to(root).as_posix()
            require(rel in SIMLOG_PATHS, 'Unexpected simulator log location: '+rel)
            info = path.lstat()
            require(stat.S_ISREG(info.st_mode) and not stat.S_ISLNK(info.st_mode)
                    and not getattr(info, 'st_file_attributes', 0) & 0x400
                    and info.st_nlink == 1, 'Regular unlinked simulator log')
            entries.append(dict(path=rel, bytes=info.st_size))
    return sorted(entries, key=lambda entry: entry['path'])


def explicit_simulator_fatal(path, source='sim.log'):
    # Inspect a bounded prefix; only newline-complete simulator FATAL records count.
    path = Path(path)
    try:
        before = path.lstat()
    except FileNotFoundError:
        return None
    require(stat.S_ISREG(before.st_mode) and not stat.S_ISLNK(before.st_mode)
            and not getattr(before, 'st_file_attributes', 0) & 0x400
            and before.st_nlink == 1, 'Regular namespace-local simulator log')
    fd = os.open(path, os.O_RDONLY | getattr(os, 'O_BINARY', 0) | getattr(os, 'O_NOFOLLOW', 0))
    with os.fdopen(fd, 'rb') as handle:
        opened = os.fstat(handle.fileno())
        require((before.st_dev, before.st_ino) == (opened.st_dev, opened.st_ino)
                and stat.S_ISREG(opened.st_mode) and opened.st_nlink == 1, 'Opened simulator log identity')
        raw = handle.read(SIMLOG_LIMIT + 1)
        after = os.fstat(handle.fileno())
    ending = path.lstat()
    require((after.st_dev, after.st_ino) == (ending.st_dev, ending.st_ino)
            and stat.S_ISREG(ending.st_mode) and not stat.S_ISLNK(ending.st_mode)
            and not getattr(ending, 'st_file_attributes', 0) & 0x400
            and ending.st_nlink == 1, 'Preserved simulator log identity')
    require(len(raw) <= SIMLOG_LIMIT and max(after.st_size, ending.st_size) <= SIMLOG_LIMIT,
            'Simulator log remains within its original limit')
    lines = raw.split(b'\n')[:-1]
    for index, line in enumerate(lines):
        prefix, separator, message = line.partition(b' ')
        if separator and prefix.startswith(b'@') and prefix[1:].isdigit() and message.startswith(b'FATAL: '):
            require(len(line) <= 8192, 'Bounded complete simulator fatal record')
            return dict(line=line.decode('utf8', errors='replace'), line_number=index+1,
                        line_sha256=hashlib.sha256(line).hexdigest(),
                        observed_prefix_bytes=len(raw), observed_prefix_sha256=hashlib.sha256(raw).hexdigest(),
                        source=source, interpreted_as_scientific_result=False)
    return None


def scan_simulator_logs(root):
    root = Path(root)
    entries = simulator_log_inventory(root)
    result = dict(files=entries, total_bytes=0, limit_exceeded=False, fatal=None)
    inspected = set()
    # Each supported path is inspected at most once per scan. Newly created
    # allowed logs are inspected before returning, with at most three additions.
    for _ in range(len(SIMLOG_PATHS)+1):
        result['files'] = entries
        result['total_bytes'] = sum(entry['bytes'] for entry in entries)
        result['limit_exceeded'] = result['total_bytes'] > SIMLOG_LIMIT
        if result['limit_exceeded']:
            return result
        pending = [entry for entry in entries if entry['path'] not in inspected]
        for entry in pending:
            found = explicit_simulator_fatal(root/entry['path'], entry['path'])
            inspected.add(entry['path'])
            if found is not None and result['fatal'] is None:
                result['fatal'] = found
        entries = simulator_log_inventory(root)
        current = {entry['path'] for entry in entries}
        require(inspected <= current, 'Previously observed simulator log disappeared')
        result['files'] = entries
        result['total_bytes'] = sum(entry['bytes'] for entry in entries)
        result['limit_exceeded'] = result['total_bytes'] > SIMLOG_LIMIT
        if result['limit_exceeded'] or current <= inspected:
            return result
    raise ValueError('Simulator log discovery did not close within bounded passes')


def command(label, args, limit, cwd, gate):
    started = time.monotonic()
    record = dict(status='NOT_STARTED', args=[str(a) for a in args], returncode=None,
                  timeout=False, trace_limit_exceeded=False, simlog_limit_exceeded=False, simulator_fatal=None,
                  hostlog_limit_exceeded=False, monitor_error=None, termination=None, spawn_error=None,
                  descendants_after_leader_exit=[], known_terminated=False)
    p = None
    try:
        require(time.time() + limit + 45 < gate['deadline_epoch'], 'Command deadline margin')
        with (ROOT / 'logs' / (label + '.stdout')).open('xb') as out, (ROOT / 'logs' / (label + '.stderr')).open('xb') as err:
            p = subprocess.Popen(record['args'], cwd=cwd, env=os.environ.copy(), stdout=out,
                                 stderr=err, start_new_session=True)
            record['status'] = 'STARTED'
            write('logs/' + label + '.owner.json', dict(pid=p.pid, pgid=p.pid,
                  start_ticks=process_start_ticks(p.pid), role=label))
            deadline = time.monotonic() + limit
            next_progress = started
            while True:
                if time.monotonic() >= next_progress:
                    rss, live = group_state(p.pid)
                    print(json.dumps(dict(status='RUNTIME_PROGRESS', elapsed_seconds=time.monotonic()-started,
                          process_group_rss_bytes=rss, live_process_count=len(live))), flush=True)
                    next_progress = time.monotonic()+60
                if label == 'runtime':
                    traces = trace_inventory(ROOT)
                    record['trace_limit_exceeded'] = traces['total_bytes'] > gate['trace_limit_bytes']
                    simlogs = scan_simulator_logs(ROOT)
                    record['simlog_inventory'] = simlogs['files']
                    record['simlog_limit_exceeded'] = simlogs['limit_exceeded']
                    record['simulator_fatal'] = simlogs['fatal']
                record['hostlog_limit_exceeded'] = any(
                    (ROOT/'logs'/(label+suffix)).stat().st_size > gate['hostlog_limit_bytes']
                    for suffix in ('.stdout', '.stderr'))
                if record['simulator_fatal'] or record['trace_limit_exceeded'] or record['simlog_limit_exceeded'] or record['hostlog_limit_exceeded']:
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
                    record['termination'] = terminate_group(p.pid, p)
                _, remaining = group_state(p.pid)
                record['returncode'] = p.poll()
                record['known_terminated'] = record['returncode'] is not None and not remaining
            except BaseException as exc:
                record['monitor_error'] = repr(exc)
                record['termination'] = terminate_group(p.pid, p)
                record['returncode'] = p.poll()
                record['known_terminated'] = record['termination']['known_terminated']
        # Catch a fatal appended during the final wait, after group termination.
        if label == 'runtime' and record['known_terminated']:
            try:
                simlogs = scan_simulator_logs(ROOT)
                record['simlog_inventory'] = simlogs['files']
                record['simlog_limit_exceeded'] = record['simlog_limit_exceeded'] or simlogs['limit_exceeded']
                record['simulator_fatal'] = record['simulator_fatal'] or simlogs['fatal']
            except BaseException as exc:
                record['monitor_error'] = 'final_simlog_scan: ' + repr(exc)
        record['wall_seconds'] = time.monotonic() - started
        record['scope'] = 'Orchestration duration, not device performance; sampled trace cutoff may overshoot during shutdown'
        passed = (record['returncode'] == 0 and record['known_terminated']
                  and not any(record[k] for k in ('simulator_fatal', 'timeout', 'trace_limit_exceeded',
                         'simlog_limit_exceeded', 'hostlog_limit_exceeded', 'monitor_error', 'spawn_error', 'descendants_after_leader_exit'))
                  and record['termination'] is None)
        record['status'] = 'PASS_COMMAND' if passed else 'FAIL_COMMAND'
        write('logs/' + label + '.status.json', record)
    return passed

