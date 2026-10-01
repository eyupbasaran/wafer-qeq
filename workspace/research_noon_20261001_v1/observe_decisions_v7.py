"""Fresh read-only observation; same pinned VM, boot and reviewed census."""
from pathlib import Path
p=Path(__file__).with_name('observe_matched_v3.py')
s=p.read_text();old='vm-census-matched-v3';assert s.count(old)==1
exec(compile(s.replace(old,'vm-census-decisions-v7'),str(p),'exec'))
