"""Exact-source bounded-read correction around the preserved native auditor.

No gate is rewritten. Only two already frozen launch-source paths may exceed
the old 64 MiB default; both must match the exact reviewed size and SHA-256.
The collection archive's explicit 768/516 MiB limits remain unchanged.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import types

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
OLD = HERE/'audit_native.py'
OLD_SHA = '59f0cebdadb34c83098e1f07a32a043683ec2089304403f92788f621a0f6d838'
RUNTIME = HERE.parent/'sdk_bridge_runtime_v1'
DEFAULT_LIMIT = 64*1024**2
LAUNCH_LIMIT = 96*1024**2
LAUNCH_IDENTITY = dict(bytes=75433069,
    sha256='c62cf44e9712036e7cd6c827f69163892dfe9e9ceeb31578162ec7680e052b41')
LAUNCH_PATHS = frozenset((RUNTIME/'bootstrap.py', RUNTIME/'launch-v1/remote-source.py'))


def need(ok, message):
    if not bool(ok): raise ValueError(message)


def identity(raw): return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def reviewed_reader(original_read):
    def read(path, limit=DEFAULT_LIMIT):
        path = Path(path)
        # Only these exact lexical absolute paths qualify. Do not resolve a
        # symlink/alias into the allowlist or broaden other transport reads.
        if path in LAUNCH_PATHS and limit == DEFAULT_LIMIT:
            value = original_read(path, LAUNCH_LIMIT)
            need(identity(value) == LAUNCH_IDENTITY, 'Exact reviewed large launch source')
            return value
        return original_read(path, limit)
    return read


def load_base():
    need(OLD.is_file() and not OLD.is_symlink(), 'Preserved regular v1 auditor')
    before = OLD.stat(); need(before.st_size <= DEFAULT_LIMIT, 'Bounded auditor source')
    source = OLD.read_bytes(); after = OLD.stat()
    need((before.st_size,before.st_mtime_ns) == (after.st_size,after.st_mtime_ns)
         and identity(source)['sha256'] == OLD_SHA, 'Exact unchanged v1 auditor')
    module = types.ModuleType('sdk_native_read_bound_adapter_v2')
    # Same directory, new producer identity; v1 executes neither CLI nor audit.
    module.__file__ = str(Path(__file__).resolve())
    exec(compile(source,str(OLD),'exec'),module.__dict__)
    module.read = reviewed_reader(module.read)
    return module


def audit(folder, admission_path, admission_sha, require_ack=False):
    base = load_base()
    value = base.audit(folder,admission_path,admission_sha,require_ack)
    value['preserved_audit_source_sha256'] = OLD_SHA
    value['local_transport_read_correction'] = dict(
        permitted_paths=sorted(str(p) for p in LAUNCH_PATHS),
        exact_source=LAUNCH_IDENTITY, default_limit_bytes=DEFAULT_LIMIT,
        exact_launch_limit_bytes=LAUNCH_LIMIT,
        all_other_read_limits_unchanged=True,
        archive_stdout_limit_bytes=768*1024**2, archive_file_limit_bytes=516*1024**2,
        scientific_receipt_clock_ACK_gates_unchanged=True)
    return value


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode',choices=('single','final'))
    for name in ('runtime-root','admission','output'):
        p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--admission-sha256',required=True)
    args = p.parse_args(); output = args.output.resolve()
    need(output.parent == HERE and not output.exists(), 'Fresh result under owned native audit folder')
    result = audit(args.runtime_root,args.admission,args.admission_sha256,args.mode == 'final')
    with output.open('x',encoding='utf8') as stream:
        json.dump(result,stream,indent=2,allow_nan=False)
    print(json.dumps(dict(status=result['status'],output=str(output),publication_claim=False,
                         native_simulator_execution_proven=result['native_simulator_execution_proven'])))
