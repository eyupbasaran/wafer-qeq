"""Use the preserved one-attempt sync, also archiving this receipt generator."""
from pathlib import Path
p=Path(__file__).with_name('sync_followup.py')
s=p.read_text()
a="('GITHUB_RECEIPT.json','BRANCH_RECEIPT.json','sync_followup.py','generate_tools.py')"
b="('GITHUB_RECEIPT.json','BRANCH_RECEIPT.json','sync_followup.py','generate_tools.py','make_sources.py','sync_extra.py')"
assert s.count(a)==1
exec(compile(s.replace(a,b),str(p),'exec'))
