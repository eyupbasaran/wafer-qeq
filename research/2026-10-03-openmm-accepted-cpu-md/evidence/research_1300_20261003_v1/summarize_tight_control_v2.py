"""Additive tighter-control screen summary; preserve all original results."""
from pathlib import Path

source = (Path(__file__).resolve().parent/'summarize_tight_control.py').read_text()
for old,new in [("'tight_control_protocol_v1.json'","'tight_control_protocol_v2.json'"),
                ("+'-v1'","+'-v2'"),("'tight_control_comparison_v1.json'","'tight_control_comparison_v2.json'")]:
    assert source.count(old)>=1
    source = source.replace(old,new)
exec(compile(source,'registered-additive-control-summary-v2','exec'))
