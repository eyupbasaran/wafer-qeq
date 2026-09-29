"""Derive a local portable ABI27 readback harness. No network or SDK invocation."""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import endpoint_audit as endpoint

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent / 'operator_harness_v2'
PINS = {'contract.py': '844f586364db51b1c290843f63154990b9fb307d25b3e9bbe5852f45c58676a8',
        'driver.py': '8f9a81616c2516bbf1014f58f4f96a9e776247cf50c2d744a1a33443b59f7172'}
FIXTURE_SHA = '412e64fd6b71437bb7fbcd1205b88e5b648881b427cc0bf5e7ebb59c952f430d'


def need(ok, message):
    if not bool(ok): raise ValueError(message)


def identity(raw): return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def replace_function(source, name, code):
    matches = [n for n in ast.parse(source).body if isinstance(n, ast.FunctionDef) and n.name == name]
    need(len(matches) == 1, 'Unique function ' + name)
    n = matches[0]; lines = source.splitlines(True)
    return ''.join(lines[:n.lineno-1]) + code.strip() + '\n' + ''.join(lines[n.end_lineno:])


def contract(source):
    source = source.replace('c42a4aabb141ab81247bdc568d766f5694e326624c22f73de4c6623a91dddd14', FIXTURE_SHA)
    source = source.replace('649ca5acf3302269af649b1058ff2e0069e1b0bc06b2e14980ab371479fac137', endpoint.INPUT_SHA)
    start, end = source.index('COMMON='), source.index('MATRIX=')
    source = source[:start] + 'COMMON=' + repr(endpoint.COMMON) + '\n' + source[end:]
    source = source.replace('V2 sampled-static readback ABI; numerical and lifecycle readbacks remain full.',
        'ABI27 resident readback: fixed static prefixes and complete dynamic terminal state.')
    source = replace_function(source, 'load_inputs', '''
def load_inputs(folder):
    folder=Path(folder); raw=read(folder/'manifest.json')
    need(identity(raw)['sha256']==FIXTURE_SHA,'Exact cold method manifest')
    m=closed_json(raw); raw=read(folder/'inputs.npz')
    need(identity(raw)['sha256']==INPUT_SHA and identity(raw)==m['artifact'],'Exact chi/B archive')
    inp=arrays(raw)
    need(set(inp)=={'pilot_input_bits'},'Only immutable chi/B; no saved solver state')
    a=inp['pilot_input_bits']; need(a.dtype==np.dtype('<u4') and a.shape==(25,40,6),'Cold owner input ABI')
    regular(a); need(np.all(a[:,:,3:].copy().view('f4')>0),'Positive Jacobi B')
    raw=read(folder/'initialization.npz')
    need(identity(raw)['sha256']==INITIALIZER_SHA,'Exact geometric matrix/metadata')
    init=arrays(raw)
    return inp,init,m
''')
    source = replace_function(source, 'plan', '''
def plan(arm):
    need(arm in ('dense','sparse'),'Fixed transport arm')
    static={**MATRIX,**(METADATA if arm=='sparse' else {})}; rows=[]
    def add(stage,name,extent,kind):
        rows.append(dict(key=stage+'_'+name,symbol=name,extent=extent,kind=kind,x=0,y=0,width=W,height=H))
    for name in ('status','lifecycle','pilot_status'):add('initial',name,*COMMON[name])
    for name,spec in static.items():add('initial',name,*spec)
    add('prepared','pilot_input_bits',*COMMON['pilot_input_bits'])
    for name,spec in COMMON.items():add('final',name,*spec)
    for name,spec in static.items():add('final',name,*spec)
    return rows
''')
    source = replace_function(source, 'check_capture', '''
def check_capture(capture,inputs,init,arm):
    rows=plan(arm); need(set(capture)=={r['key'] for r in rows},'Closed resident readback set')
    for row in rows:
        a=capture[row['key']]
        need(a.dtype==np.dtype(row['kind']) and a.shape==(H,W,row['extent']),'Resident readback ABI '+row['key'])
    for name in ('status','lifecycle','pilot_status'):
        need(np.all(capture['initial_'+name]==0),'Cold initial '+name)
    for stage in ('initial','final'):check_static(capture,static_arrays(init,arm),stage)
    for stage in ('prepared','final'):
        need(np.array_equal(capture[stage+'_pilot_input_bits'],inputs['pilot_input_bits']),'Immutable method input '+stage)
    # Preserve error/cap numerical outcomes for the independent host auditor.
    # Readback completion alone never asserts valid outputs or convergence.
    return dict(readback_protocol='abi27_fixed_static_prefixes_full_dynamic',
        full_runtime_CSR_persistence_verified=False,full_runtime_metadata_persistence_verified=False,
        unread_static_tail_bytes_observed=False,all6000_method_input_words_echoed=True,
        terminal_status_requires_source_specific_audit=True,full_solver_qualified=False)
''')
    return source


def driver(source):
    source = source.replace('V2: same two-H session, full dynamic readback, fixed static prefixes only.',
        'ABI27: one cold resident solver entry; full terminal readback, no numerical acceptance claim.')
    for old, new in (('PASS_TWO_H_READBACK_V2_ONLY', 'PASS_RESIDENT_READBACK_ABI27_ONLY'),
                     ('FAIL_TWO_H_SESSION_V2', 'FAIL_RESIDENT_SESSION_ABI27'),
                     ('FAIL_TWO_H_PREFLIGHT_V2', 'FAIL_RESIDENT_PREFLIGHT_ABI27'),
                     ('v2_fixed_static_prefixes_full_dynamic', 'abi27_fixed_static_prefixes_full_dynamic')):
        source = source.replace(old, new)
    need(source.count("('input_bits','run_config')") == 2, 'Exactly two input inventory anchors')
    source = source.replace("('input_bits','run_config')", "('pilot_input_bits',)")
    old = "np.all(capture['initial_status']==0) and np.all(capture['initial_lifecycle']==0)"
    need(source.count(old) == 1, 'Cold-session anchor')
    source = source.replace(old, old + " and np.all(capture['initial_pilot_status']==0)")
    source = source.replace('native_execution_proven=False,performance_claimed=False,',
        'native_execution_proven=False,performance_claimed=False,full_solver_qualified=False,H_applications_cap=400,')
    source = replace_function(source, 'preflight', '''
def preflight(build,admission_path,admission_sha,arm):
    raw=c.read(admission_path); c.need(c.identity(raw)['sha256']==admission_sha,'Exact fresh resident compile admission')
    a=c.closed_json(raw)
    c.need(a['schema']=='geometric-resident-qeq-compile-admission-v1' and a['arm']==arm and a['ABI']==27,'Resident ABI27 arm')
    expected={'dense':'885fe7371ac39b627291964b5394a04ba851fc425fe98e7e962b6c5e39b1e609',
              'sparse':'eae2b7a279c0698e5d88925ed92d10dc9161d87adc5095809e406d8cf1555d9e'}
    c.need(a['source_manifest_sha256']==expected[arm] and a['arithmetic_policy']=='all-neumaier','Exact resident source/arithmetic')
    c.need(a['fixture_manifest_sha256']==c.FIXTURE_SHA and a['initializer_archive_sha256']==c.INITIALIZER_SHA
        and a['cold_input_sha256']==c.INPUT_SHA,'Original matrix and cold chi/B provenance')
    c.need(a['stored_compute_images']==1000 and a['max_low_memory_end']<=48128 and
        a['max_low_load_end']<=48128 and a['all_initializers_verified'] is True,'Complete-grid linked fit and initializers')
    c.need(a['compile_ack_verified'] is True and a['compile_receipt_sha256'] and a['compile_ack_sha256'],'Actual compile custody')
    build=Path(build); c.need(build.is_dir() and not build.is_symlink(),'Compiled tree')
    actual={}
    for path in build.rglob('*'):
        c.need(not path.is_symlink(),'No compiled links')
        if path.is_file():actual[path.relative_to(build).as_posix()]=c.identity(c.read(path))
    c.need(actual==a['build_inventory'] and 1001<=len(actual)<=1200,'Closed actual compiled tree')
    return a
''')
    return source


def write(path, raw):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as f:f.write(raw)


def run(output):
    output=Path(output).resolve(); need(output.parent==HERE and not output.exists(),'Fresh portable harness')
    for name, transform in (('contract.py',contract),('driver.py',driver)):
        raw=(PARENT/name).read_bytes(); need(identity(raw)['sha256']==PINS[name],'Exact two-H harness parent')
        code=transform(raw.decode()); ast.parse(code)
        write(output/name,code.encode())
    manifest=(HERE/'inputs-v1/manifest.json').read_bytes()
    need(identity(manifest)['sha256']==FIXTURE_SHA,'Pinned local method manifest')
    for name,path,pin in (('manifest.json',HERE/'inputs-v1/manifest.json',FIXTURE_SHA),
            ('inputs.npz',HERE/'inputs-v1/inputs.npz',endpoint.INPUT_SHA),
            ('initialization.npz',HERE.parent/'operator_harness_v1/fixture-v1/initialization.npz',endpoint.INIT_SHA)):
        raw=path.read_bytes(); need(identity(raw)['sha256']==pin,'Exact fixture '+name)
        write(output/'fixture'/name,raw)
    freeze={n:identity((output/n).read_bytes()) for n in PINS}
    write(output/'FREEZE.json',(json.dumps(freeze,indent=2,sort_keys=True)+'\n').encode())
    print(json.dumps(dict(status='LOCAL_RESIDENT_HARNESS_PREPARED_UNQUALIFIED',files=freeze,
        SDK_called=False,compiler_called=False,native_launch_ready=False),indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True)
    run(p.parse_args().output)
