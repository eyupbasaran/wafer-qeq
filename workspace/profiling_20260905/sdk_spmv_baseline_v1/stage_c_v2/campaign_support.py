"""Reuse authenticated Stage-C v1 host machinery without touching its files."""
import hashlib
import json
from pathlib import Path
import sys
import types

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent/'stage_c_v1/package-v1'
PARENT_SHA = 'bca02be2a8ddb532ba1449eafe2999160858e901b7ad46c176820bcbf5e3b66a'
REMOTE = '/home/ubuntu/qeq-sdk-native-correctness-20260908-v2'


def sha_bytes(data): return hashlib.sha256(data).hexdigest()


def parent_manifest():
    data = (PARENT/'package_manifest.json').read_bytes()
    if sha_bytes(data) != PARENT_SHA: raise ValueError('Parent manifest changed')
    return json.loads(data)


def parent_bytes(name):
    record = parent_manifest()['files'][name]
    data = (PARENT/name).read_bytes()
    if len(data) != record['bytes'] or sha_bytes(data) != record['sha256']:
        raise ValueError('Parent file changed: '+name)
    return data


def module(name, source_name):
    value = types.ModuleType(name)
    value.__file__ = str(PARENT/source_name)
    exec(compile(parent_bytes(source_name), value.__file__, 'exec'),value.__dict__)
    return value


common = module('_stage_c_v2_pinned_common','common.py')


def transport():
    previous = sys.modules.get('common')
    sys.modules['common'] = common
    try: value = module('_stage_c_v2_pinned_transport','remote_ops.py')
    finally:
        if previous is None: sys.modules.pop('common',None)
        else: sys.modules['common'] = previous
    old = value.REMOTE
    if value.PROBE.count(old) != 1: raise ValueError('Unexpected probe namespace count')
    value.HERE, value.REMOTE = HERE, REMOTE
    value.PROBE = value.PROBE.replace(old,REMOTE)
    return value
