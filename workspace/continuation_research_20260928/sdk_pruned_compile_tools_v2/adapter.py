"""Compile-only v2: unchanged compiler, explicit whole-operation reservation.

Derive from preserved unlaunched v1. Root alone prepares or uses transport.
"""
import hashlib
from pathlib import Path

_V1 = Path(__file__).resolve().parent.parent / 'sdk_pruned_compile_tools_v1/adapter.py'
_V1_SHA = '59e1517d4d37cfa9b15b3d951d6206ad18ff4394de4e2282232b7dbef231d068'
WHOLE_RESERVATION_SECONDS = 2400
BOUND_SECONDS = dict(launch_transport=120, detached_child_wait=1440,
                    two_owned_group_terminations=42, guard_finish=30,
                    publication=120, retrieval=180, acknowledgement=120,
                    scheduling_and_preflight_margin=348)
if sum(BOUND_SECONDS.values()) != WHOLE_RESERVATION_SECONDS:
    raise ValueError('Exact whole-operation reservation sum')


def _v1_source():
    raw = _V1.read_bytes()
    if _V1.is_symlink() or hashlib.sha256(raw).hexdigest() != _V1_SHA:
        raise ValueError('Preserved unlaunched v1 adapter changed')
    return raw.decode().split("\nif __name__ == '__main__':", 1)[0]


exec(compile(_v1_source(), str(_V1) + '::bounded-v2', 'exec'), globals())
_v1_adapted_source = adapted_source


def adapted_source():
    code = _v1_adapted_source()
    changes = [
        ("time.time()+1680<c.DEADLINE,'Entire compile-only operation fits renewed deadline'",
         "time.time()+2400<c.DEADLINE,'Entire compile/retrieval/ACK reservation fits renewed deadline'"),
        ("boot=c.regular(BASE/'bootstrap.py').decode()", "boot=bounded_bootstrap(c)"),
        ("c.need(re.fullmatch(r'v[1-9][0-9]*',version),'Fresh named version')",
         "c.need(version=='v2','Exactly fresh pruned compile v2 namespace')"),
        ("'/home/ubuntu/qeq-sdkresident3000-pruned-20260928-compile-v[1-9][0-9]*'",
         "'/home/ubuntu/qeq-sdkresident3000-pruned-20260928-compile-v2'"),
        ("p.add_argument('--version',default='v1')", "p.add_argument('--version',default='v2')"),
    ]
    for before, after in changes:
        if code.count(before) != 1:
            raise ValueError('Unique v2 reservation adaptation: ' + before)
        code = code.replace(before, after, 1)
    return code


_v2_validate_candidate = validate_candidate
exec(compile(adapted_source(), str(_BASE) + '::resident-pruned-bounded-v2', 'exec'), globals())
validate_candidate = _v2_validate_candidate


def bounded_bootstrap(c):
    raw = c.regular(BASE/'bootstrap.py')
    c.need(c.ident(raw)['sha256'] == PINS['bootstrap.py'], 'Exact inherited bootstrap')
    code = raw.decode()
    edits = [
        ("time.time()+1680<manifest['deadline_epoch'],'Compilation and publication fit deadline'",
         "time.time()+2400<manifest['deadline_epoch'],'Full compile/retrieval/ACK reservation fits deadline'"),
        ("signal.setitimer(signal.ITIMER_REAL,remaining)",
         "signal.setitimer(signal.ITIMER_REAL,min(120,remaining))"),
    ]
    for before, after in edits:
        c.need(code.count(before) == 1, 'Unique bounded bootstrap anchor')
        code = code.replace(before, after, 1)
    compile(code, 'compile-v2-bounded-publication-bootstrap', 'exec')
    return code


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        print('FAIL_CLOSED: ' + repr(exc), file=sys.stderr)
        sys.exit(2)
