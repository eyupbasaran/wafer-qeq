"""Local, exclusive three-epoch derivative of the frozen compensated operator."""
import argparse
import difflib
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
BASE=ROOT/'continuation_research_20260923/compensated_spmv_candidate_v1/candidate-v1'
BASE_SHA='e6007810ac7954271b0271b48158315fbec6bda843fadb954386849a8e76f5f7'
EDITS={
    'kernel.csl': (
        ('var run_config = @zeros([2]u32); // epoch1..4, fixed modes 0,1,1,0',
         'var run_config = @zeros([2]u32); // epochs1..3, ordinary mode0 only'),
        ('// This candidate admits one ordinary product in a fresh runtime only.\n'
         '    if (run_config[0] != 1 or last_completed_epoch != 0 or\n'
         '        run_config[1] != 0) { bad += 1; }',
         '// Three ordinary products in one fresh runtime; epochs must be consecutive.\n'
         '    if (run_config[0] == 0 or run_config[0] > 3 or\n'
         '        run_config[0] != last_completed_epoch + 1 or\n'
         '        run_config[1] != 0) { bad += 1; }')),
    'hypersparse_spmv/pe.csl': (
        ('const h_mode: u32 = 0; // First-call compensated ordinary specialization; serial Hq unreachable.',
         'const h_mode: u32 = 0; // Three-call compensated ordinary specialization; serial Hq unreachable.'),
        ('    if (mode != 0 or epoch != 1 or\n',
         '    if (mode != 0 or epoch == 0 or epoch > 3 or\n'))}

def need(ok,label):
    if not ok:raise ValueError(label)

def identity(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())

def authenticated_sources():
    raw=(BASE/'manifest.json').read_bytes()
    need(identity(raw)['sha256']==BASE_SHA,'Pinned compensated parent manifest')
    manifest=json.loads(raw)
    actual={p.relative_to(BASE/'source').as_posix() for p in (BASE/'source').rglob('*') if p.is_file()}
    need(len(actual)==1009 and actual==set(manifest['sources']),'Closed parent source inventory')
    sources={}
    for name,pin in manifest['sources'].items():
        path=BASE/'source'/name
        need(not path.is_symlink(),'Regular parent source')
        sources[name]=path.read_bytes();need(identity(sources[name])==pin,'Parent source identity: '+name)
    return manifest,sources

def transform(sources):
    candidate=dict(sources)
    for name,edits in EDITS.items():
        raw=sources[name]
        for before,after in edits:
            before,after=before.encode(),after.encode()
            need(raw.count(before)==1,'Unique source edit: '+name)
            raw=raw.replace(before,after,1)
        candidate[name]=raw
    need({n for n in sources if sources[n]!=candidate[n]}==set(EDITS),'Only admission/comment files changed')
    return candidate

def derive(output):
    output=Path(output).resolve()
    need(output.is_relative_to(HERE) and output!=HERE and not output.exists(),'Fresh local derivative namespace')
    manifest,sources=authenticated_sources();candidate=transform(sources)
    diff=''.join(''.join(difflib.unified_diff(sources[n].decode().splitlines(True),candidate[n].decode().splitlines(True),
        fromfile='parent/source/'+n,tofile='repeat/source/'+n)) for n in sorted(EDITS))
    output.mkdir(exist_ok=False)
    for name,raw in candidate.items():
        p=output/'source'/name;p.parent.mkdir(parents=True,exist_ok=True)
        with p.open('xb') as f:f.write(raw)
    with (output/'changes.diff').open('xb') as f:f.write(diff.encode())
    _,after=authenticated_sources();need(after==sources,'Parent remains byte-identical')
    record=dict(status='PASS_LOCAL_THREE_CALL_SOURCE_DERIVATION_ONLY',
        parent_manifest_sha256=BASE_SHA,parent_sources=manifest['sources'],
        original_manifest_sha256=manifest['original_manifest_sha256'],original_sources=manifest['original_sources'],
        sources={n:identity(raw) for n,raw in candidate.items()},
        generator=identity(Path(__file__).read_bytes()),diff=identity(diff.encode()),
        modified_files=sorted(EDITS),unchanged_file_count=1007,
        all1000_matrix_initializers_byte_identical=True,extra_declared_data_bytes=0,
        arithmetic_reset_status_routing_and_protocol_unchanged=True,
        sequence=[dict(epoch=e,mode=0,input=label) for e,label in enumerate(('q55','q48','q55'),1)],
        scope='Exactly three sequential ordinary mode0 calls in one fresh runtime; no solver integration.',
        compiler_invoked=False,native_execution=False,linked_fit_proven=False,
        repeated_call_qualification_proven=False,numerical_accuracy_proven=False,performance_claimed=False)
    with (output/'manifest.json').open('x',encoding='utf8',newline='\n') as f:
        json.dump(record,f,indent=2,sort_keys=True,allow_nan=False);f.write('\n')
    print(json.dumps(dict(status=record['status'],modified_files=record['modified_files'],
        unchanged_file_count=1007,manifest=identity((output/'manifest.json').read_bytes())),indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();derive(a.output)
