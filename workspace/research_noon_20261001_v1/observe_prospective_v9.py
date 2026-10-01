"""Fresh read-only pre-source census using the unchanged pinned observer."""
from pathlib import Path
p=Path(__file__).with_name('observe_matched_v3.py')
s=p.read_text();old='vm-census-matched-v3';assert s.count(old)==1
exec(compile(s.replace(old,'vm-census-prospective-v9'),str(p),'exec'))
