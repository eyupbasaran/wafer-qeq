"""Prospective longer-time, smaller-cell extension of the matched MD worker."""
from pathlib import Path

wrapper = Path('production_md_worker_v2.py').read_text()
marker = "exec(compile(source,'registered-production-md-v2','exec'))"
assert wrapper.count(marker) == 1
addition = '''
extra = {
    "Path('production_md_protocol_v1.json')":"Path('mobile_1ps_protocol_v1.json')",
    "exec(compile(prefix,'registered-production-md-model','exec'))": """scale_replacements = {
    'range(4)':'range(1)',
    '(16,1)':'(1,1)',
    'Water(8)':'Water(2)',
    '== 64':'== 4',
    '%8':'%2',
    'range(64)':'range(4)',
}
expected_counts = {'range(4)':4,'(16,1)':1,'Water(8)':1,'== 64':1,'%8':2,'range(64)':2}
for old,new in scale_replacements.items():
    assert prefix.count(old) == expected_counts[old], (old,prefix.count(old))
    prefix = prefix.replace(old,new)
exec(compile(prefix,'registered-mobile-1ps-model','exec'))
assert w.n == 3864 and w.ne == 1200 and len(positions) == 3864""",
    "'continuous_48_step_seconds'":"'continuous_1000_step_seconds'",
    "summary = {'observer_protocol'":"summary = {'md_protocol':'mobile_1ps_protocol_v1.json','observer_protocol'",
}
for old,new in extra.items():
    assert source.count(old) == 1, (old,source.count(old))
    source = source.replace(old,new)
exec(compile(source,'registered-mobile-1ps-md','exec'))
'''
wrapper = wrapper.replace(marker,addition)
exec(compile(wrapper,'registered-mobile-1ps-wrapper','exec'))
