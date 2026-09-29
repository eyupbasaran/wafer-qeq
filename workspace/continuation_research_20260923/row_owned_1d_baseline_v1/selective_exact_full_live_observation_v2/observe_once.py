"""A separate read-only observation; never retry or relaunch the original experiment."""
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
BASE = HERE.parent / 'selective_exact_full_transport_diagnosis_v1/diagnose_once.py'
BASE_SHA = 'bb3f5e4c8556108368593ad9520da6f879d72f6002449aa532ca53e6128925b5'
PRIOR = HERE.parent / 'selective_exact_full_runtime_control_v1/runtime-v1'


def item(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def main():
    raw = BASE.read_bytes()
    if item(raw)['sha256'] != BASE_SHA:
        raise ValueError('Exact previously reviewed read-only diagnostic source')
    for name, expected in {
        'intent.json': '56405b77f530dbb5f6c7e3b961bb76357470da7393e584955f9844a64d38dc23',
        'result.json': '54b1630bf5e45b1ce35943be4efb3ffda7f33dd809ae6e9dd787aa9e5421b330',
    }.items():
        if item((PRIOR / name).read_bytes())['sha256'] != expected:
            raise ValueError('Preserved original runtime record ' + name)
    if (HERE / 'capture-v1').exists():
        raise ValueError('Fresh separate observation only; no retry')
    with (HERE / 'observation-intent.json').open('x', encoding='utf8') as stream:
        json.dump(dict(
            purpose='Observe original simulator process activity after its original transport loss',
            producer=item(Path(__file__).read_bytes()), parent_diagnostic=item(raw),
            earlier_successful_observation='selective_exact_full_transport_diagnosis_v1/capture-v1',
            remote_code_unchanged=True, one_ssh_connection=True, remote_writes=0,
            new_runtime_sessions=0, compiler_invocations=0, retries=0,
            recovery_connection_untouched=True, scientific_progress_not_inferred_from_cpu_activity=True,
        ), stream, indent=2)
    spec = importlib.util.spec_from_file_location('preserved_read_only_diagnostic_v2', BASE)
    module = importlib.util.module_from_spec(spec)
    exec(compile(raw, str(BASE), 'exec'), module.__dict__)
    # Only the fresh local capture path and local producer identity change.
    module.HERE = HERE
    module.__file__ = str(Path(__file__).resolve())
    return module.main()


if __name__ == '__main__':
    raise SystemExit(main())
