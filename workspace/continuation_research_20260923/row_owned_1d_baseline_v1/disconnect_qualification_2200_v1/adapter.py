"""Additive deadline-only version of the reviewed detached launcher."""
import ast
import hashlib
from pathlib import Path
import types

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent/'disconnect_safe_launch_v1/derive.py'
PARENT_SHA = '9975f1764bde20e6ff7c13ab5554be3f6319afc391689de1b5123f8857715b80'
DEADLINE_EPOCH = 1790190000
REPLACEMENTS = (
    ('2026-09-23T10:00:00+03:00', '2026-09-23T22:00:00+03:00'),
    ('2026-09-23T07:00:00+00:00', '2026-09-23T19:00:00+00:00'),
    ('1790146800', '1790190000'), ('10AM Istanbul', '22:00 Istanbul'),
)

def source():
    raw = PARENT.read_bytes()
    if hashlib.sha256(raw).hexdigest() != PARENT_SHA:
        raise ValueError('Reviewed parent source changed')
    text = raw.decode()
    for old, new in REPLACEMENTS:
        if old not in text: raise ValueError('Missing deadline anchor')
        text = text.replace(old, new)
    ast.parse(text)
    return text

def module():
    value = types.ModuleType('detached_2200_source_only')
    exec(compile(source(), str(PARENT)+'-deadline2200', 'exec'), value.__dict__)
    return value

def toy_detach():
    """Use identical child setsid/stdio/owner code; hold SSH parent until teardown."""
    d = module()
    prefix, rest = d.DETACH.split('if pid:', 1)
    unused, child = rest.split('os.setsid()', 1)
    parent = '''if pid:
    try:
        until=time.monotonic()+15
        while not (root/'ready.json').exists():
            need(time.monotonic()<until,'Detached child ready deadline')
            time.sleep(.05)
        ready=json.loads((root/'ready.json').read_text())
        print('READY '+json.dumps(dict(nonce=nonce,ready=ready,
            ready_sha256=digest(root/'ready.json'))),flush=True)
        # Real SSH teardown closes this pipe. The detached child cannot use it.
        while True:
            print('TRANSPORT_HEARTBEAT',flush=True)
            time.sleep(.1)
    except BaseException:
        os._exit(0)
'''
    text = prefix+parent+'os.setsid()'+child
    ast.parse(text)
    return text, d.contract('pass\n', 'runtime', 60)
