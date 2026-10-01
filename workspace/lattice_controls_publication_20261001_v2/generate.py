"""Correct only archive-census source and use blob API for large manifest."""
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;OLD=ROOT/'lattice_controls_publication_20261001_v1'
s=(OLD/'package.py').read_text()
before="expected_keys={(c,r,a,s) for c in CASES for r in range(repeats) for a in ARMS for s in range(20 if c=='water' else 16)}"
after="""steps={c:[f['step'] for f in json.loads(z.read('workspace/matched_projected_controls_20261001_v1/inputs-v1/'+c+'/INDEX.json'))['frames']] for c in CASES}
            assert all(len(steps[c])==len(set(steps[c]))==(20 if c=='water' else 16) for c in CASES)
            expected_keys={(c,r,a,step) for c in CASES for r in range(repeats) for a in ARMS for step in steps[c]}"""
assert s.count(before)==1;s=s.replace(before,after)
before="    for p in HERE.glob('*.py'):add(p)"
after="""    previous=ROOT/'lattice_controls_publication_20261001_v1'
    for p in previous.rglob('*'):
        if p.is_file() and p.suffix in ('.py','.json','.txt'):add(p)
    for p in HERE.glob('*'):
        if p.is_file() and p.suffix in ('.py','.json','.md'):add(p)"""
assert s.count(before)==1;s=s.replace(before,after)
with (HERE/'package.py').open('x') as f:f.write(s)
s=(OLD/'publish.py').read_text()
before="remote=json.loads(call('manifest',[GH,'api','repos/eyupbasaran/wafer-qeq/contents/workspace/'+HERE.name+'/MANIFEST.json?ref='+commit]))"
after="""blob=git('manifest-blob','rev-parse',commit+':workspace/'+HERE.name+'/MANIFEST.json')
    remote=json.loads(call('manifest',[GH,'api','repos/eyupbasaran/wafer-qeq/git/blobs/'+blob]))"""
assert s.count(before)==1;s=s.replace(before,after)
with (HERE/'publish.py').open('x') as f:f.write(s)
print('CREATED_CENSUS_CORRECTED_PACKAGE_AND_LARGE_MANIFEST_PUBLISHER')
