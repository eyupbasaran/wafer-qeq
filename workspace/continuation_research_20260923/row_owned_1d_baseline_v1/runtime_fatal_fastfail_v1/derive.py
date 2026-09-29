"""Add an explicit simulator-fatal stop to the existing scoped supervisor."""
import hashlib, json
from pathlib import Path
HERE = Path(__file__).resolve().parent
PARENT = HERE.parent/'packing_tax_runtime_control_v2/process_support.py'
PARENT_SHA = '944baa8444c9720a812b8f2f4e4d5f02342df889650df2c22db27e3e2071712d'
HELPER = '''
def explicit_simulator_fatal(path):
    # Inspect a bounded prefix; only newline-complete simulator FATAL records count.
    path = Path(path)
    if not path.exists():
        return None
    require(path.is_file() and not path.is_symlink(), 'Regular namespace-local simulator log')
    with path.open('rb') as handle:
        raw = handle.read(1024 * 1024 + 1)
    require(len(raw) <= 1024 * 1024, 'Simulator log remains within its original limit')
    lines = raw.split(b'\\n')[:-1]
    for index, line in enumerate(lines):
        prefix, separator, message = line.partition(b' ')
        if separator and prefix.startswith(b'@') and prefix[1:].isdigit() and message.startswith(b'FATAL: '):
            require(len(line) <= 8192, 'Bounded complete simulator fatal record')
            return dict(line=line.decode('utf8', errors='replace'), line_number=index+1,
                        line_sha256=hashlib.sha256(line).hexdigest(),
                        observed_prefix_bytes=len(raw), observed_prefix_sha256=hashlib.sha256(raw).hexdigest(),
                        source='sim.log', interpreted_as_scientific_result=False)
    return None

'''

def once(text, before, after):
    if text.count(before) != 1:
        raise ValueError('Exact supervisor anchor: '+repr(before))
    return text.replace(before, after, 1)

def derive():
    raw = PARENT.read_bytes()
    if hashlib.sha256(raw).hexdigest() != PARENT_SHA:
        raise ValueError('Pinned original scoped supervisor')
    text = raw.decode()
    text = once(text, '\ndef command(label, args, limit, cwd, gate):', HELPER+'\ndef command(label, args, limit, cwd, gate):')
    text = once(text, "timeout=False, trace_limit_exceeded=False, simlog_limit_exceeded=False,", "timeout=False, trace_limit_exceeded=False, simlog_limit_exceeded=False, simulator_fatal=None,")
    anchor = "                    record['simlog_limit_exceeded'] = simlog.exists() and simlog.stat().st_size > 1024 * 1024"
    text = once(text, anchor, anchor+"\n                    if not record['simlog_limit_exceeded']:\n                        record['simulator_fatal'] = explicit_simulator_fatal(simlog)")
    anchor = "                if record['trace_limit_exceeded'] or record['simlog_limit_exceeded'] or record['hostlog_limit_exceeded']:"
    text = once(text, anchor, "                if record['simulator_fatal'] or record['trace_limit_exceeded'] or record['simlog_limit_exceeded'] or record['hostlog_limit_exceeded']:")
    text = once(text, "('timeout', 'trace_limit_exceeded',", "('simulator_fatal', 'timeout', 'trace_limit_exceeded',")
    anchor = "        record['wall_seconds'] = time.monotonic() - started"
    final_scan = """        # Catch a fatal appended during the final wait, after group termination.
        if label == 'runtime' and record['known_terminated'] and not record['simulator_fatal']:
            try:
                record['simulator_fatal'] = explicit_simulator_fatal(ROOT / 'sim.log')
            except BaseException as exc:
                record['monitor_error'] = 'final_simlog_scan: ' + repr(exc)
"""
    text = once(text, anchor, final_scan+anchor)
    compile(text, 'process_support.py', 'exec')
    return text

if __name__ == '__main__':
    target = HERE/'process_support.py'
    with target.open('x', encoding='utf8', newline='\n') as out:
        out.write(derive())
    print(json.dumps(dict(status='PASS_LOCAL_FATAL_FASTFAIL_SOURCE_ONLY', sha256=hashlib.sha256(target.read_bytes()).hexdigest(), network_connections=0)))
