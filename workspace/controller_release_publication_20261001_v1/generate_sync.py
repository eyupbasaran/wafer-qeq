"""Fresh follow-up receipt sync; no archive, numerical source or tag mutation."""
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
s=(ROOT/'lattice_controls_publication_20261001_v2/sync_followup.py').read_text()
changes={
 'research/lattice-qualified-controls-v1':'research/controller-release-qualification-v1',
 'observe_lattice_v4.py':'observe_release_v5.py',
 'vm-census-lattice-v4':'vm-census-release-v5',
 'Verify complete qualified controls Release and preserve idle VM census':'Verify lifecycle qualification Release and preserve diagnosis source receipt',
 "files=[HERE/n for n in ('GITHUB_RECEIPT.json','BRANCH_RECEIPT.json','sync_followup.py')]":"files=[HERE/n for n in ('GITHUB_RECEIPT.json','BRANCH_RECEIPT.json','sync_followup.py','generate_sync.py')]\n    files += [ROOT/'lattice_cost_diagnostic_20261001_v1'/n for n in ('answer-sources.json','answer-sources.html')]",
 "src.suffix in ('.py','.json','.txt')":"src.suffix in ('.py','.json','.txt','.html')"}
for before,after in changes.items():assert s.count(before)==1;s=s.replace(before,after)
compile(s,'sync_followup.py','exec')
with (HERE/'sync_followup.py').open('x',newline='\n') as f:f.write(s)
print('GENERATED_RECEIPT_SYNC')
