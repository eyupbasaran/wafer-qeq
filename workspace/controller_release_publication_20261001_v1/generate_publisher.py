"""Version the proven private publisher with explicit scoped substitutions."""
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
s=(ROOT/'lattice_controls_publication_20261001_v2/publish.py').read_text()
changes={
 'research/lattice-qualified-controls-v1':'research/controller-release-qualification-v1',
 'research-lattice-qualified-controls-2026-10-01':'research-controller-release-qualification-2026-10-01',
 '98f9608e7cf2e331744b1d43a68b0db35b1c4889':'1764857a372f5dc7205219ecf8ee3adeb972c772',
 'PASS_ALL_MEMBERS_AND_2520_ACCEPTED_RECORDS':'PASS_ALL_MEMBERS_AND_420_RELEASE_QUALIFIED_RECORDS',
 'Preserve complete five-case qualified control comparison and all paid correction costs':'Qualify common controller release with420 exact accepted outputs and cost diagnosis',
 'Complete qualified five-case QEq controls with paid endpoint correction':'Exact controller-release qualification and complete-control cost diagnosis'}
for before,after in changes.items():assert s.count(before)==1;s=s.replace(before,after)
compile(s,'publish.py','exec')
with (HERE/'publish.py').open('x',newline='\n') as f:f.write(s)
print('GENERATED_PRIVATE_INCREMENTAL_PUBLISHER')
