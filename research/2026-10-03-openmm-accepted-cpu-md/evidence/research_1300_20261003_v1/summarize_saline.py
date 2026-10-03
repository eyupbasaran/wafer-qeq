"""Include all registered salt MD pairs; never substitute successful runs."""
from pathlib import Path

source = (Path(__file__).resolve().parent/'summarize_production_md.py').read_text()
changes = {
    "f'production-md-b{trial}-{method}-v2-capture/files'":"f'saline-md-b{trial}-{method}-v1-capture/files'",
    '[0,48]':'[0,1000]',
    "['continuous_48_step_seconds']":"['continuous_1000_step_seconds']",
    "'production_md_protocol_v1.json + production_md_protocol_v2.json'":"'saline_protocol_v1.json'",
    "'production_md_comparison_v2.json'":"'saline_md_comparison_v1.json'",
    'Three matched48fs continuous MD segments':'Three matched1ps continuous MD segments at1200electrodes/3800particles,856SPCEwaters and16NaClpairs',
    'integrator.step(48)':'integrator.step(1000)',
    "'retained_failure':'production-md-b0-baseline-v1 SIGSEGV is separate retained negative evidence, not counted as a timing. v2 prospectively fixes mixed CPU-library loading without changing solver or model.'":
        "'retained_failure':'All registered salt arms retained; earlier production-md-v1 observer-library crash remains separate negative evidence and is not counted as a timing.'",
}
for old,new in changes.items():
    assert source.count(old) >= 1,(old,source.count(old))
    source = source.replace(old,new)
exec(compile(source,'registered-salt-md-summary','exec'))
