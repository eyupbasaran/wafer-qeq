"""Known pre-spawn Windows argument-limit recovery; no prior push to retry."""
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent
assert not (HERE/'PUSH_INTENT.json').exists()
source=(HERE/'publish.py').read_text()
old="git('stage','add','--',*sorted(DOCS),*sorted(prep['copied']))"
assert source.count(old)==1
source=source.replace(old,"git('stage','add','--',*sorted(DOCS),*sorted({'/'.join(n.split('/')[:2]) for n in prep['copied']}))")
source=source.replace("mode+'-'+label","('push-v2' if mode=='push' else mode)+'-'+label")
with (HERE/'PRESPAWN_FAILURE.json').open('x') as f:
    json.dump(dict(status='KNOWN_PRESPAWN_WINDOWS_ARGUMENT_LIMIT',operation='git add',error='WinError206',commit_attempted=False,push_attempted=False,repair='Stage bounded workspace prefixes and verify exact staged file census against PREPARE.json',scientific_evidence_changed=False),f,indent=2)
ns={'__file__':str(HERE/'publish.py'),'__name__':'matched_bounded_stage'}
exec(compile(source,'matched-push-prefix-v2','exec'),ns);ns['run']('push')
