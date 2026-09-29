"""Read-only compiler experiment checks; no runtime or scientific computation."""
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
V2=HERE.parent


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    root=HERE/'evidence'
    records=json.loads((root/'retrieval-manifest.json').read_text())['files']
    actual={p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file()}
    assert actual==set(records)|{'retrieval-manifest.json'}
    for name,record in records.items():
        path=root/name
        assert not path.is_symlink() and path.stat().st_size==record['bytes'] and sha(path)==record['sha256']
    parent=json.loads((V2/'package-v1/package_manifest.json').read_text())
    assert sha(V2/'package-v1/package_manifest.json')=='991046bd44e89ddd3a794db22f09143b0c5b8a810d99efeeda6912f14a9c1b36'
    source={name:record for name,record in parent['files'].items() if name.startswith('source/')}
    assert len(source)==11
    for name,record in source.items():assert records[name]==record
    completed=json.loads((root/'completed.json').read_text())
    assert completed['sdk_runtime_calls']==0 and completed['performance_result'] is None and len(completed['cases'])==1
    case=completed['cases'][0]
    assert case['name']=='source-no-routes' and case['exit_code']==0 and case['compiler_only'] and not case['automatic_retry']
    assert sha(root/'logs/source-no-routes.log')==case['log_sha256']
    old=json.loads((V2/'evidence-v1/logs/compile-candidate.json').read_text())
    expected=[x for x in old['argv'] if x!='--out-routes']
    expected[expected.index('-o')+1]=case['argv'][case['argv'].index('-o')+1]
    assert expected==case['argv'] and '--out-routes' in old['argv'] and old['exit_code']==250
    images={p.name for p in (root/'build-source-no-routes/bin').glob('out_*.elf')}
    assert images, 'Successful compiler emitted no compute ELF files'
    assert not (root/'build-canary').exists() and not (root/'capture').exists()
    report={'status':'compiler-flag-diagnostic-validated','unchanged_source_files':11,
        'v2_compiler_exit_with_out_routes':250,'compiler_exit_without_out_routes':0,
        'compute_elf_file_count':len(images),'compute_elf_names':sorted(images),
        'elf_to_105_pe_placement_qualified':False,'canary_compiled':False,'sdk_runtime_calls':0,'performance_result':None,
        'retrieval_file_count':len(actual),'retrieval_manifest_sha256':sha(root/'retrieval-manifest.json'),
        'interpretation':'For these fixed v2 sources and SDK, removing --out-routes resolved compilation. Fresh source/output namespaces also changed. The exact internal compiler pass/cause is unknown.',
        'next_gate':'Validate ELF placement/grouping and allocated sections, then a separately scoped runtime qualification. Filename count is not a PE count; compilation alone does not validate numerical outputs.'}
    with (HERE/'analysis.json').open('x') as f:json.dump(report,f,indent=2,sort_keys=True)
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()
