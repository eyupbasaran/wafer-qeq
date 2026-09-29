"""Dispatch to unchanged authenticated arithmetic adapters; no solver or reference."""
import hashlib
import importlib.util
from pathlib import Path
HERE=Path(__file__).resolve().parent
PINS={'ordinary':(HERE.parent/'selective_stop_policy_v1/adapter.py','0d28e0ebe67d3e040930c597d5fd678571a5d94ea40996753d6eb08cf243dce3'),
      'pairwise':(HERE.parent/'pairwise_stop_policy_v1/adapter.py','fd0b8daf44bb42f34b00a6f494d5f6bd6ca695c99992f8c2f69f0063b301f39a')}


def make_ops(base,model_apply,arm,guard):
    if arm not in ('naive_all','naive_hp_pairwise_hq','naive_hp_neumaier_hq'):raise ValueError('Fixed three arithmetic policies only')
    key='pairwise' if arm=='naive_hp_pairwise_hq' else 'ordinary'
    path,pin=PINS[key];raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=pin:raise ValueError('Exact preserved arithmetic adapter')
    spec=importlib.util.spec_from_file_location('generality_'+key+'_adapter',path);m=importlib.util.module_from_spec(spec)
    exec(compile(raw,str(path),'exec'),m.__dict__)
    return m.make_ops(base,model_apply,arm,guard)
