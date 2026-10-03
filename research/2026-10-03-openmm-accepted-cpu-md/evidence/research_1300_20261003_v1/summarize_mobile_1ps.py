"""Prospective aggregate of every registered one-ps matched pair."""
from pathlib import Path

source = (Path(__file__).resolve().parent/'summarize_production_md.py').read_text()
changes = {
    "f'production-md-b{trial}-{method}-v2-capture/files'":"f'mobile-1ps-b{trial}-{method}-v1-capture/files'",
    '[0,48]':'[0,1000]',
    "['continuous_48_step_seconds']":"['continuous_1000_step_seconds']",
    "'production_md_protocol_v1.json + production_md_protocol_v2.json'":"'mobile_1ps_protocol_v1.json + production_md_protocol_v2.json'",
    "'production_md_comparison_v2.json'":"'mobile_1ps_comparison_v1.json'",
    'Three matched48fs continuous MD segments':'Three matched1ps continuous MD segments at1200electrodes/3864particles',
    'integrator.step(48)':'integrator.step(1000)',
}
for old,new in changes.items():
    assert source.count(old) >= 1,(old,source.count(old))
    source = source.replace(old,new)
exec(compile(source,'registered-one-ps-summary','exec'))
