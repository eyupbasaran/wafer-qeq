"""Local-only derivation of bounded progress-trace runtime controls."""
import importlib.util
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
BASE = Path(__file__).resolve().parent
PARENT = BASE.parent / 'checkpoint_probe_v1'
PARENT_BUILDER_SHA = '01be632716ddf8dedf248815c36c345b300e130419f0d96e90d0b67cef21072b'
PARENT_DRIVER_SHA = 'd64a212be2787ef7d36a1ddb7153683e8e3e3c7455b8d028308058fb133cb057'
CANDIDATE_SHA = '6fa932e2aa9ed4fce0a408e1eb2b0442663220ab98204576448ef5a9e0b584ff'
NAMESPACE = '/home/ubuntu/qeq-checkpoint-trace2-20260922-runtime-v1'
JOB = 'qeq-checkpoint-trace2-runtime-v1-20260922'
PRIOR_NAMESPACE = '/home/ubuntu/qeq-checkpoint-trace2-full-20260922-compile-v1'
PRIOR_JOB = 'qeq-checkpoint-trace2-full-compile-v1-20260922'
SCHEMA = 'qeq-checkpoint-progress-trace-source-v2'


def ident(raw):
    import hashlib
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def need(ok, label):
    if not ok:
        raise ValueError(label)


def parent_builder():
    path = PARENT / 'runtime_builder.py'
    raw = path.read_bytes()
    need(ident(raw)['sha256'] == PARENT_BUILDER_SHA, 'Exact reviewed parent builder')
    spec = importlib.util.spec_from_file_location('trace_parent_builder', path)
    mod = importlib.util.module_from_spec(spec)
    exec(compile(raw, str(path), 'exec'), mod.__dict__)
    return mod


def driver_source():
    raw = (PARENT / 'probe_driver.py').read_bytes()
    need(ident(raw)['sha256'] == PARENT_DRIVER_SHA, 'Exact five-array ABI2 parent driver')
    old = b'qeq-checkpoint-restart-probe-source-v1'
    need(raw.count(old) == 1, 'One driver schema admission')
    return raw.replace(old, SCHEMA.encode(), 1)


STREAM_HELPER = '''
class TraceMarkerTail:
    """Bounded incremental newline-only log forwarding; raw log is authoritative."""
    MAX_LOG = 1024 * 1024
    MAX_READ = 65536
    MAX_LINE = 2048
    MAX_MARKERS = 400
    def __init__(self, path):
        self.path = Path(path)
        self.offset = 0
        self.pending = b''
        self.markers = 0
        self.identity = None
    def drain(self):
        if not self.path.exists():
            return
        import stat
        st = self.path.lstat()
        require(stat.S_ISREG(st.st_mode) and not self.path.is_symlink(), 'Regular sim.log')
        require(st.st_size <= self.MAX_LOG and st.st_size >= self.offset, 'Bounded append-only sim.log')
        identity = (st.st_dev, st.st_ino)
        require(self.identity is None or self.identity == identity, 'Same sim.log identity')
        self.identity = identity
        with self.path.open('rb') as stream:
            stream.seek(self.offset)
            data = stream.read(min(self.MAX_READ, self.MAX_LOG - self.offset))
        self.offset += len(data)
        lines = (self.pending + data).split(b'\\n')
        self.pending = lines.pop()
        require(len(self.pending) <= self.MAX_LINE, 'Bounded partial sim.log line')
        for line in lines:
            require(len(line) <= self.MAX_LINE, 'Bounded sim.log line')
            if b'QTR' in line:
                require(self.markers < self.MAX_MARKERS, 'Bounded marker count')
                text = line.rstrip(b'\\r').decode('ascii', errors='strict')
                print('TRACE_MARKER ' + text, flush=True)
                self.markers += 1
    def summary(self):
        return dict(bytes_read=self.offset, markers_forwarded=self.markers,
                    pending_partial_bytes=len(self.pending), complete_lines_only=True)

'''


def configured(inspector_sha):
    b = parent_builder()
    b.BASE = BASE
    b.NAMESPACE, b.JOB = NAMESPACE, JOB
    b.PRIOR_NAMESPACE, b.PRIOR_JOB = PRIOR_NAMESPACE, PRIOR_JOB
    b.CANDIDATE_SHA = CANDIDATE_SHA
    b.DRIVER_SHA = ident(driver_source())['sha256']
    b.INSPECTOR_SHA = inspector_sha
    return b


def support_source():
    b = parent_builder()
    text = b.support_source().decode()
    text = b.change(text, '\ndef command(label, args, limit, cwd, gate):',
                    STREAM_HELPER + '\ndef command(label, args, limit, cwd, gate):')
    text = b.change(text, '    p = None\n    try:',
                    "    p = None\n    marker_tail = TraceMarkerTail(ROOT/'sim.log')\n    try:")
    text = b.change(text, "                if label == 'runtime':\n                    traces = trace_inventory(ROOT)",
                    "                if label == 'runtime':\n                    marker_tail.drain()\n                    traces = trace_inventory(ROOT)")
    text = b.change(text, "        record['wall_seconds'] = time.monotonic() - started", """        if label == 'runtime':
            try:
                # At most 16 bounded reads: do not lose lines flushed during teardown.
                for _ in range(16):
                    before = marker_tail.offset
                    marker_tail.drain()
                    if marker_tail.offset == before:
                        break
                record['trace_marker_stream'] = marker_tail.summary()
            except BaseException as exc:
                record['monitor_error'] = repr(exc)
        record['wall_seconds'] = time.monotonic() - started""")
    return text.encode()


def remote_source(receipt_sha, audit_sha, support_sha, inspector_sha):
    b = configured(inspector_sha)
    text = b.remote_source(receipt_sha, audit_sha, support_sha).decode()
    text = b.change(text,
        'runtime_seconds=7200,runner_seconds=7380,outer_seconds=7440,\n              transport_seconds=7800',
        'runtime_seconds=3600,runner_seconds=3780,outer_seconds=3840,\n              transport_seconds=4200')
    text = text.replace('qeq-checkpoint-restart-probe-source-v1', SCHEMA)
    text = text.replace('qeq-checkpoint-probe-runtime-v1', 'qeq-checkpoint-trace2-runtime-v1')
    text = text.replace('PASS_CHECKPOINT_PROBE_READBACK_ONLY', 'PASS_CHECKPOINT_TRACE_READBACK_ONLY')
    return text.encode()


def ack_source():
    text = configured('unused').ack_source().decode()
    return text.replace('PASS_CHECKPOINT_PROBE_READBACK_ONLY', 'PASS_CHECKPOINT_TRACE_READBACK_ONLY').encode()


def launch_source():
    b = configured('unused')
    text = b.launch_source().decode()
    text = text.replace("full-compile-v2", "full-compile-v1")
    text = b.change(text, 'time.time()+7500<deadline_epoch', 'time.time()+3900<deadline_epoch')
    text = b.change(text, "'child.wait(timeout=7440)'", "'child.wait(timeout=3840)'")
    text = b.change(text, 'deadline_epoch=time.time()+8100', 'deadline_epoch=time.time()+4500')
    text = text.replace('qeq-checkpoint-probe-runtime-v1', 'qeq-checkpoint-trace2-runtime-v1')
    return text.encode()


def outputs(receipt_sha, audit_sha, inspector_sha):
    support = support_source()
    files = {'process_support.py': support,
             'remote_once.py': remote_source(receipt_sha, audit_sha, ident(support)['sha256'], inspector_sha),
             'acknowledge_once.py': ack_source(), 'launch_once.py': launch_source()}
    for name, raw in files.items():
        compile(raw, name, 'exec')
    compile(driver_source(), 'probe_driver.py', 'exec')
    return files


def prepare(receipt_sha, audit_sha, inspector_sha, provenance):
    out = BASE / 'runtime_control_v1'
    need(not out.exists(), 'Exclusive fresh runtime control directory')
    need(not (BASE/'probe_driver.py').exists(), 'Exclusive trace driver')
    files = outputs(receipt_sha, audit_sha, inspector_sha)
    driver = driver_source()
    out.mkdir()
    with (BASE/'probe_driver.py').open('xb') as f:
        f.write(driver)
    for name, raw in files.items():
        with (out/name).open('xb') as f:
            f.write(raw)
    with (out/'preparation.json').open('x') as f:
        json.dump(dict(parent_builder_sha256=PARENT_BUILDER_SHA,
            parent_driver_sha256=PARENT_DRIVER_SHA, driver=ident(driver),
            outputs={name: ident(raw) for name, raw in files.items()}, provenance=provenance,
            network_connections=0, runtime_sessions=0), f, indent=2)
    return files
