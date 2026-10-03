"""Use a plugin-neutral observer without changing the registered science."""
import faulthandler
faulthandler.enable()
import hashlib
import json
from pathlib import Path

patch = json.loads(Path('production_md_protocol_v2.json').read_text())
source = Path('production_md_worker.py').read_text()
assert hashlib.sha256(source.encode()).hexdigest() == 'a30b24b98d5cb21ec2f5c601a80d48c27aca94698362b9c20b600998d092ca8e'
changes = {
    "ROOT/'official-observer-build-v2/official-observer.so'":"ROOT/'plugin-neutral-observer-build-v1/plugin-neutral-observer.so'",
    '8c2704b18975251b8068d1a01e2ce9d7d2bdcf9d4d0e888d814ef355e4c942e8':patch['observer_sha256'],
    "exec(compile(prefix,'registered-production-md-model','exec'))":"exec(compile(prefix,'registered-production-md-model','exec'))\nprint(json.dumps({'phase':'model_initialized'}),flush=True)",
    'observer = ct.CDLL(str(observer_path))':'''observer = ct.CDLL(str(observer_path))
cpu_paths = sorted(set(line.split()[-1] for line in Path('/proc/self/maps').read_text().splitlines() if 'libOpenMMCPU.so' in line))
assert cpu_paths == [str((plugin_directory/'libOpenMMCPU.so').resolve())],cpu_paths
print(json.dumps({'phase':'single_cpu_library_confirmed','cpu_paths':cpu_paths}),flush=True)''',
    'initial_time = time.monotonic()':"print(json.dumps({'phase':'initial_charge_begin'}),flush=True)\ninitial_time = time.monotonic()",
    'rows.append(endpoint(0,q))':"print(json.dumps({'phase':'initial_charge_returned','seconds':initial_seconds}),flush=True)\nrows.append(endpoint(0,q))",
    '    rc = observer.official_cpu_gradient':"    print(json.dumps({'phase':'native_observer_begin','step':step}),flush=True)\n    rc = observer.official_cpu_gradient",
    "    assert rc == 0,error.value":"    assert rc == 0,error.value\n    print(json.dumps({'phase':'native_observer_returned','step':step}),flush=True)",
    "summary = {'variant':variant":"summary = {'observer_protocol':'production_md_protocol_v2.json','single_cpu_library_paths':cpu_paths,'variant':variant",
}
for old,new in changes.items():
    assert source.count(old) == 1,(old,source.count(old))
    source = source.replace(old,new)
exec(compile(source,'registered-production-md-v2','exec'))
