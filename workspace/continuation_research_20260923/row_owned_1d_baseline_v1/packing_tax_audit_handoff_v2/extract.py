"""Extract the already-accepted raw audit without re-running a native/data audit."""
import argparse,hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;BASE=HERE.parent
PACK=BASE/'packing_tax_falsifier_v1';CONTROL=BASE/'packing_tax_runtime_control_v2'
FINAL=BASE/'packing-tax-final-audit-v2/result.json'
PINS={BASE/'packing_tax_runtime_v2/finalize.py':'a45d0c377e4ff250b59959b8a98c862b66e61f6de49edd817e3946eeff8d3f45',
      PACK/'native_preview/audit_saved.py':'d0b5f59eb68df429a5ed8e9ee15c4e857f53cd23c152b7254e2f079e8f47b5a8',
      PACK/'compare_dense_saved.py':'65210e3adb43f64fad74b37fd41728545ae6ab3eab51d4e4a5a411913fb157aa'}

def need(value,label):
    if not bool(value):raise ValueError(label)
def identity(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def read(path):
    path=Path(path);need(path.is_file() and not path.is_symlink(),'Regular evidence');a=path.stat()
    need(a.st_size<=64*1024**2,'Bounded evidence');raw=path.read_bytes();b=path.stat()
    need((a.st_size,a.st_mtime_ns)==(b.st_size,b.st_mtime_ns) and len(raw)==a.st_size,'Stable evidence');return raw
def select(final):
    need(final['status']=='PASS_NATIVE_ISOLATED_PACKING_MICROKERNEL' and final['native_execution_proven'] is True
        and final['all_results_acknowledged'] is True and final['hardware_execution'] is False,'Canonical accepted simulator/custody result')
    for key in ('NoC_measured','whole_halo_speedup','formal_integrated_lower_bound','production_memory_fit','solver_qualified'):
        need(final[key] is False,'No expanded claim '+key)
    need(final['scientific_products']==0 and final['comparison_thresholds_changed'] is False,'No products/threshold changes')
    local=final['local'];need(local['status']=='PASS_ALL_PACKING_TAX_RAW_WORDS_AND_LOCAL_CLOCKS'
        and local['complete_case_denominator']==len(local['cases'])==14 and local['entries_audited']==350
        and local['native_custody_join_required'] is True,'Exact complete embedded raw audit')
    return local
def write_exclusive(directory,local,record):
    directory=Path(directory);need(not directory.exists(),'Fresh extraction directory');directory.mkdir()
    raw=json.dumps(local,indent=2,allow_nan=False).encode()
    with (directory/'raw-audit.json').open('xb') as f:f.write(raw)
    record=dict(record,raw_audit=identity(raw),raw_audit_object_unchanged=True)
    with (directory/'extraction.json').open('x',encoding='utf8') as f:json.dump(record,f,indent=2,allow_nan=False)
    return record
def run(final_sha,output):
    need(type(final_sha) is str and len(final_sha)==64 and all(c in '0123456789abcdef' for c in final_sha),'Explicit canonical-final SHA')
    output=Path(output).resolve();need(output.parent==PACK and not output.exists(),'Owned exclusive output')
    pins={}
    def get(path,sha=None):
        path=Path(path).resolve();raw=read(path);pin=identity(raw)
        need(sha is None or pin['sha256']==sha,'Exact evidence '+str(path));pins[str(path)]=pin;return raw
    for path,sha in PINS.items():get(path,sha)
    final=json.loads(get(FINAL,final_sha));local=select(final)
    retrieved=CONTROL/'runtime-v1/retrieved';receipt=json.loads(get(retrieved/'retrieval-manifest.json',final['runtime_receipt_sha256']))
    need(receipt['job']=='qeq-packing-tax1pe-runtime-v2-20260923' and receipt['returncode']==0,'Exact successful runtime receipt')
    ack=json.loads(get(CONTROL/'acknowledgement-v1/result.json'))
    need(ack['status']=='PASS_EXACT_RECEIPT_ACKNOWLEDGED' and ack['receipt_sha256']==final['runtime_receipt_sha256']
        and ack['job']==receipt['job'] and ack['remote_completion_confirmed'] is True and ack['all_jobs_received'] is True
        and ack['final_shutdown_requested'] is False and ack['final_deadline_uptime'] is None
        and ack['live_compiler_linker_container_simulator']==[],'Completed exact ACK')
    observed=set();fixture={(PACK/'fixture-v1'/n).resolve() for n in ('manifest.json','inputs.npz','oracle-local-only.npz')}
    fixture_seen=set();capture=(retrieved/'output').resolve()
    for path,value in local['input_files'].items():
        resolved=Path(path).resolve();need(identity(get(resolved))==value,'Every preserved raw audit input')
        if resolved in fixture:fixture_seen.add(resolved)
        else:
            need(resolved.parent==capture,'Only exact captured files or local fixture')
            name='output/'+resolved.name;need(receipt['files'][name]==value,'Raw word archive in authenticated receipt');observed.add(name)
    expected={n for n in receipt['files'] if n.startswith('output/')}
    need(observed==expected and len(observed)==380 and fixture_seen==fixture,'Closed378 captures + result/session +3 fixture files')
    for path,value in pins.items():need(identity(read(path))==value,'Evidence unchanged after extraction checks')
    return write_exclusive(output,local,dict(status='PASS_EXTRACTED_CANONICAL_RAW_AUDIT_WITH_CUSTODY_JOIN',
        canonical_final_sha256=final_sha,runtime_receipt_sha256=final['runtime_receipt_sha256'],
        compile_receipt_sha256=final['compile_receipt_sha256'],input_files=pins,extractor=identity(Path(__file__).read_bytes()),
        new_audit_execution=False,new_runtime_execution=False,all14_cases_retained=True,
        RHS1_comparable_cases=7,RHS2_descriptive_cases=7,comparison_native_custody_flag_must_remain_unchanged=True))
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--final-sha256',required=True);parser.add_argument('--output',type=Path,required=True)
    a=parser.parse_args();print(json.dumps(run(a.final_sha256,a.output),indent=2))


