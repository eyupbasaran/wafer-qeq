"""Local exact-byte evidence extraction. Never imports solver/auditor code."""
import argparse
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
CPU = Path('C:/Users/eyupa/Documents/ChatGPT/SC Asia/experiments/resident_solver_v1/cpu_control997_v1')
LONG = ROOT/'continuation_research_20260928/dense_longrun_1700_v1'
KEYS = ('pilot_input_bits', 'pilot_vectors', 'pilot_status', 'pilot_scalars', 'root_time')


def identity(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    out = args.output.resolve()
    if out.exists() or out.parent != HERE:
        raise ValueError('Fresh direct child bundle required')
    out.mkdir()
    files = {}

    def copy(source, destination, pin=None):
        source = Path(source)
        if not source.is_file() or source.is_symlink():
            raise ValueError('Regular source required')
        raw = source.read_bytes()
        entry = identity(raw)
        if pin is not None and entry['sha256'] != pin:
            raise ValueError('Historical pin mismatch: '+str(source))
        target = out/destination
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('xb') as f:
            f.write(raw)
        try:
            origin = source.relative_to(ROOT).as_posix()
        except ValueError:
            origin = 'cpu_control997_v1/'+source.relative_to(CPU).as_posix()
        files[destination] = dict(entry, source=origin)
        return destination

    problem_files = {
        'water3000': {
            'matrix': copy(CPU/'inputs/h32_csr.npz', 'problems/water3000/matrix.npz', '762d698c587afed8fa16e09a7946b3fee3e844ec3c4d4936ba6bf52305bb7421'),
            'inputs': copy(CPU/'inputs/solver-inputs.npz', 'problems/water3000/inputs.npz', '6de80db4ea3708c018a216a2f7534716c42d7979ff2ea70e4c2fe47e42c19331'),
            'reference': copy(CPU/'audit_inputs/reference.npz', 'problems/water3000/reference.npz', 'c4982c3643fa4061200017bdbf6db91b1015471e859d7a692711acef0fcba8e9'),
            'fixture': copy(ROOT/'continuation_research_20260926/operator_harness_v1/fixture-v1/initialization.npz', 'problems/water3000/fixture.npz', 'a5dcd623cff8c0e24969ea3aac0018ee5eb82a41ce7d8e3ad39f377c5d72da8b'),
        },
        'cho105': {
            'reference': copy(ROOT/'continuation_research_20260928/cho105_review_v1/reference-LOCAL-ONLY-v1/reference.npz', 'problems/cho105/reference.npz', 'bd07f9f3f64cce6c76dbcd5aba246459cadb31dabb027225f936486245d98c3a'),
            'fixture': copy(ROOT/'ordinary_control_20260930_v1/admission-v1/fixture/matrix-arrays.npz', 'problems/cho105/fixture.npz', 'b5e81a785530760bdb346fcf9e062633a77f239e423069b57a617ea2758b3e10'),
        },
    }
    specs = [('water3000_dense_abi27', 'water3000', 27, 40, 25,
              LONG/'qeq-denseabi27-20260928-longrun-v1/retrieval-v1/retrieved/output',
              LONG/'terminal_audit_v1/capture-v1/stdout.txt',
              '7c8f96ac5f3dc6f770373039332067c2e0ef2f4bcccd374234e0ff741393dbeb')]
    comparison_path = ROOT/'ordinary_control_20260930_v1/comparison-v1/result.json'
    cmp = json.loads(comparison_path.read_bytes())
    names = [('ordinary_abi32', 'ordinary_control_20260930_v1/runtime-v1',32),
             ('selective_abi30_first','continuation_research_20260928/selective_runtime_selective_v1',30),
             ('selective_abi30_repeat','continuation_research_20260928/selective_runtime_selective_v2',30),
             ('accurate_abi30_first','continuation_research_20260928/selective_runtime_allcomp_v1',30),
             ('accurate_abi30_repeat','continuation_research_20260928/selective_runtime_allcomp_v2',30),
             ('accurate_abi29','continuation_research_20260928/cho105_runtime_v1',29)]
    for name, path, abi in names:
        prior = cmp['rows'][name]
        specs.append((name,'cho105',abi,5,7,ROOT/path/'retrieval-v1/retrieved/output',
                      ROOT/prior['source'],prior['identity']['sha256']))
    cases = []
    for name, problem, abi, width, height, folder, audit, pin in specs:
        prefix = 'runs/'+name+'/'
        audit_bytes = audit.read_bytes()
        report = json.loads(audit_bytes)
        for key, filename in [('session_metadata','capture.json'),('session_result','result.json')]:
            if identity((folder/filename).read_bytes()) != report[key]:
                raise ValueError('Saved auditor does not bind '+name+' '+filename)
        meta = json.loads((folder/'capture.json').read_bytes())
        if meta['result'] != json.loads((folder/'result.json').read_bytes()):
            raise ValueError('Session metadata mismatch')
        capture = (folder/'capture.npz').read_bytes()
        if identity(capture) != {k:meta['result']['capture'][k] for k in ('bytes','sha256')}:
            raise ValueError('Aggregate capture identity mismatch')
        for filename in ('capture.json','result.json','capture.npz'):
            copy(folder/filename,prefix+filename)
        raw = {}
        for key in KEYS:
            filename='raw/final_'+key+'.npz'
            record = [x for x in meta['records'] if x['key']=='final_'+key]
            if len(record)!=1 or record[0]['path']!=filename or identity((folder/filename).read_bytes())!={k:record[0][k] for k in ('bytes','sha256')}:
                raise ValueError('Raw transfer identity mismatch')
            raw[key] = copy(folder/filename,prefix+filename)
        cases.append(dict(id=name,problem=problem,abi=abi,width=width,height=height,
                          prefix=prefix,raw=raw,audit=copy(audit,prefix+'saved-audit.json',pin)))
    copy(comparison_path,'records/saved-comparison.json')
    copy(ROOT/'ordinary_control_20260930_v1/terminal-join-v1/result.json','records/ordinary-saved-custody.json')
    copy(LONG/'terminal_audit_v1/join-capture-v1/stdout.txt','records/water-saved-custody.json')
    for folder in ('fsai_reuse_decision_20260929_v1','fsai_cho_feasibility_20260929_v1'):
        for filename in ('DECISION.md','PUBLICATION_GAPS.md'):
            copy(ROOT/folder/filename,'context/'+folder+'/'+filename)
    for filename in ('RESULT.md','FOLLOWUP_ADMISSION_LIMITS.md'):
        copy(ROOT/'sdk_physical0_specialization_20260930_v1'/filename,'context/sdk-physical0/'+filename)
    for name in ('verify.py','test_verify.py','README.md','PROTOCOL.md','requirements.txt','CLAIMS.md'):
        copy(HERE/name,name)
    manifest=dict(schema='qeq-compact-endpoint-evidence-v1',problems=problem_files,cases=cases,files=files,
                  rights='Private reviewer use only; public redistribution rights unreviewed',
                  full_research_archive=False)
    raw=json.dumps(manifest,indent=2,sort_keys=True,allow_nan=False).encode()+b'\n'
    with (out/'MANIFEST.json').open('xb') as f:f.write(raw)
    print(json.dumps(dict(status='BUILT_EXACT_BYTE_SUBSET',manifest=identity(raw),files=len(files)+1,
                          bytes=sum(x['bytes'] for x in files.values())+len(raw))))


if __name__=='__main__':main()
