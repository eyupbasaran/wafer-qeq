"""Scoped derivative of the verified private-branch publisher."""
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
s=(ROOT/'neutralized_controls_publication_20261001_v1/publish.py').read_text()
changes={
 'research/bounded-neutralization-controls-v1':'research/lattice-qualified-controls-v1',
 'research-bounded-neutralization-controls-2026-10-01':'research-lattice-qualified-controls-2026-10-01',
 '57bdda66fd90c9f17ef103b96bfce20cc34484ed':'98f9608e7cf2e331744b1d43a68b0db35b1c4889',
 'PASS_ALL_MEMBERS_AND_914_PARTIAL_RECORDS':'PASS_ALL_MEMBERS_AND_2520_ACCEPTED_RECORDS',
 'Preserve bounded endpoint correction failure, complete cost evidence and exact fixed point':'Preserve complete five-case qualified control comparison and all paid correction costs',
 'Bounded QEq endpoint correction and its AuO fixed-point failure':'Complete qualified five-case QEq controls with paid endpoint correction'}
for a,b in changes.items():assert a in s;s=s.replace(a,b)
with (HERE/'publish.py').open('x') as f:f.write(s)
print('CREATED_COMPLETE_COMPARISON_PUBLISHER')
