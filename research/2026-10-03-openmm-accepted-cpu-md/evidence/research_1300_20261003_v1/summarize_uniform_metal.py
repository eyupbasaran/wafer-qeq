"""All registered new-regime pairs, using the same primary summary logic."""
from pathlib import Path

source=(Path(__file__).resolve().parent/'summarize_production_md.py').read_text()
changes={
    "f'production-md-b{trial}-{method}-v2-capture/files'":"f'uniform-metal-md-b{trial}-{method}-v1-capture/files'",
    '[0,48]':'[0,1000]',"['continuous_48_step_seconds']":"['continuous_1000_step_seconds']",
    "'production_md_protocol_v1.json + production_md_protocol_v2.json'":"'uniform_metal_protocol_v1.json'",
    "'production_md_comparison_v2.json'":"'uniform_metal_md_comparison_v1.json'",
    'Three matched48fs continuous MD segments':'Three matched1ps continuous MD segments at1200electrodes/3800particles with856SPCEwaters,16NaClpairs,equal0.1nm electrodewidth,zeroTF and symmetric1V difference',
    'integrator.step(48)':'integrator.step(1000)',
    "'retained_failure':'production-md-b0-baseline-v1 SIGSEGV is separate retained negative evidence, not counted as a timing. v2 prospectively fixes mixed CPU-library loading without changing solver or model.'":
    "'retained_failure':'All registered new-regime arms retained; earlier failed campaigns remain separate negative evidence and are not counted as timings.'"
}
for old,new in changes.items():
    assert source.count(old)>=1,(old,source.count(old))
    source=source.replace(old,new)
exec(compile(source,'registered-uniform-metal-summary','exec'))
