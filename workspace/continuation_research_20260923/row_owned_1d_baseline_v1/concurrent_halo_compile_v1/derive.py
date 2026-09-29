"""Small transport compile-only derivative; no network during generation/preparation."""
import argparse, ast, contextlib, difflib, hashlib, importlib.util, json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
BASE = HERE.parent
ROOT = HERE.parents[2]
PARENT = BASE/'scalar_sum_40x25_compile_v2'
SOURCE = BASE/'concurrent_halo_native_v1'
CANDIDATE = SOURCE/'review-v1'
CANDIDATE_SHA = 'e32de3484241e11ddada946d6c4813b0d8bc1e8df2fae3d436a9ff1423a846eb'
INITIALIZER_SHA = 'fdd1f48cb5359bbca9bee3436723f50e2d7a5f41ef4b33b1a1bbbd96defe87f3'
ARRAY_SHA = '4e70ab3158b20ae9179c5848181443b884b260e9b7aeb8acd55cd0c71b781bbd'
JOB = 'qeq-concurrent-halo12-compile-v1-20260923'
NAMESPACE = '/home/ubuntu/qeq-concurrent-halo12-20260923-compile-v1'
SCHEMA = 'concurrent-halo12-compile-v1'
STATUS = 'PASS_COMPILED_SMALL_CONCURRENT_HALO_TRANSPORT'
PRIOR = BASE/'cho105_full_v1/centered_fpops_outline_source_v1/compile_control_v1'
PRIOR_JOB = 'qeq-cho105-centered-fpops-outline-compile-v1-20260923'
PRIOR_NAMESPACE = '/home/ubuntu/qeq-cho105-centered-fpops-outline-20260923-compile-v1'
PRIOR_RECEIPT = 'bd0e333561cd5c659f68ea2a8b659ce25139af6830fc97cb2a2ac6297548c289'
PRIOR_STATUS = 'PASS_COMPILED_CHO105_CENTERED_FPOPS_OUTLINE'
PINS = {'control.py': '8f38c65623ac3fffa874beb58b0cd9e33bd42f3f214369b5c56790019d41a1ae',
        'remote.py': '00c4f9b780d0f099375ab1599c4f7e42e5befefb45c04c81268607a3796b9570',
        'lifecycle.py': '12496d05026f900508061dd152f41961ee6c5194aad0704eebcc6ea474d4559c',
        'collector.py': 'c9228565fd604ceb637b334d8ef03b130d944f57cafc05c941dad14775309d2a'}
OLD_DERIVER = BASE/'scalar_sum_40x25_compile_v1/derive.py'
OLD_DERIVER_SHA = '0441fa4ef05a80b30c8d1dff1dbd2fd5e9f37b3263c50e17ec6bf333b0e0102e'
AUDIT = BASE/'mapping_bitset_screen_v1/saved-audit-v1.json'
AUDIT_SHA = '454e3780b7108750b77b660314af292fcd62dc0e39bffe298f2cf7d045a19cf9'
VENDOR = ROOT/'profiling_20260905/sdk_spmv_baseline_v1/vendor-v1/SOURCE_MANIFEST.json'
VENDOR_SHA = 'e52dd46cb606a59d471d23666c385f5125ad37cb47b8f63985ceef8c8d7dd8a3'

def need(ok, label):
    if not bool(ok): raise ValueError(label)
def ident(raw): return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())
def read(path): return json.loads(Path(path).read_bytes())
def pin(path, digest):
    raw = Path(path).read_bytes(); need(ident(raw)['sha256'] == digest, 'Pinned '+str(path)); return raw
def load(path, name, digest=None):
    if digest: pin(path, digest)
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m; spec.loader.exec_module(m); return m
@contextlib.contextmanager
def bind(name, module):
    old = sys.modules.get(name); sys.modules[name] = module
    try: yield
    finally:
        if old is None: sys.modules.pop(name, None)
        else: sys.modules[name] = old
def once(text, old, new):
    need(text.count(old) == 1, 'Unique source anchor '+old[:80]); return text.replace(old, new, 1)
def function(text, name):
    return ast.get_source_segment(text, next(n for n in ast.parse(text).body if isinstance(n, ast.FunctionDef) and n.name == name))
def replace_fn(text, name, source): return once(text, function(text, name), source.rstrip())
def assign(text, name, value):
    nodes = [n for n in ast.parse(text).body if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in n.targets)]
    need(len(nodes) == 1, 'One assignment '+name); n = nodes[0]; lines = text.splitlines(True)
    return ''.join(lines[:n.lineno-1])+name+'='+repr(value)+'\n'+''.join(lines[n.end_lineno:])

CONTRACT = '''def verify_sources_contract(candidate,initializer=None):
    need(candidate['schema']=='concurrent-bitset-halo-native-preview-v1' and candidate['status']=='PASS_LOCAL_SOURCE_PREVIEW_ONLY','Frozen small transport preview')
    need(candidate['geometry']==dict(width=4,height=3,owned=3,n=36,max_rhs=2,compact_capacity=15)
         and candidate['parameters']==dict(pcols=4,prows=3),'Exact12-owner geometry')
    expected={'kernel.csl','layout.csl','third_party/cerebras_allreduce/pe.csl','third_party/cerebras_allreduce/layout.csl'}|{'metadata/pe_%02d.csl'%o for o in range(12)}
    need(set(candidate['sources'])==expected and candidate['source_file_count']==16,'Closed sixteen-source inventory')
    need(candidate['sequence']==[dict(epoch=1,rhs=1),dict(epoch=2,rhs=2),dict(epoch=3,rhs=1)],'Three fixed prospective entries')
    need(all(candidate[k] is False for k in ('compiled_fit','SDK_execution','matrix_present','solver_acceptance','performance_claimed')),'Transport-only source qualification')
    need(candidate['initializer_manifest']['sha256']==INITIALIZER_SHA and candidate['metadata_archive']['sha256']==ARRAY_SHA,'Exact initializer identities')
    need(initializer is not None and initializer['schema']=='concurrent-halo-initializers-v1' and initializer['owner_count']==12
         and len(initializer['entries'])==72 and initializer['expected_total_bytes']==624,'All12 owner/six-array source manifest')
'''
VERIFY = '''def verify_sources(root,manifest):
    need(identity(root/'candidate-manifest.json')['sha256']==CANDIDATE_SHA==manifest['candidate_manifest_sha256'],'Exact transport source manifest')
    need(identity(root/'initializer-manifest.json')['sha256']==INITIALIZER_SHA,'Exact metadata initializer manifest')
    candidate=json.loads((root/'candidate-manifest.json').read_text());initializer=json.loads((root/'initializer-manifest.json').read_text())
    verify_sources_contract(candidate,initializer)
    need(identity(root/'metadata.npz')==candidate['metadata_archive'],'Exact metadata archive')
    for name,pin in candidate['sources'].items():need(identity(root/'source'/name)==pin and manifest['files']['source/'+name]==pin,'Exact source '+name)
    return initializer
'''
PACKAGE = '''def package_paths():
    directory=CANDIDATE;raw=t.regular_bytes(directory/'manifest.json')
    need(t.sha(raw)==CANDIDATE_SHA,'Exact reviewed transport preview')
    cm=json.loads(raw);imraw=t.regular_bytes(directory/'initializer-manifest.json')
    need(t.sha(imraw)==INITIALIZER_SHA,'Exact metadata initializer manifest');im=json.loads(imraw);verify_sources_contract(cm,im)
    need(t.item(t.regular_bytes(directory/'metadata.npz'))==cm['metadata_archive'],'Exact metadata archive')
    need({p.relative_to(directory/'source').as_posix() for p in (directory/'source').rglob('*') if p.is_file()}==set(cm['sources']),'Closed authored source tree')
    paths={}
    for name,pin in cm['sources'].items():
        t.safe_name(name);p=directory/'source'/name;need(t.item(t.regular_bytes(p))==pin,'Exact source '+name);paths['source/'+name]=p
    paths.update({'candidate-manifest.json':directory/'manifest.json','initializer-manifest.json':directory/'initializer-manifest.json',
        'metadata.npz':directory/'metadata.npz','remote.py':HERE/'remote.py','elf_metadata.py':HERE/'elf_metadata.py',
        'process_support.py':SUPPORT_ROOT/'attempt-v1/retrieved/process_support.py','elf_gate.py':SUPPORT_ROOT/'attempt-v1/retrieved/elf_gate.py'})
    for name,pin in {'process_support.py':'944baa8444c9720a812b8f2f4e4d5f02342df889650df2c22db27e3e2071712d',
        'elf_gate.py':'49df3b3eaf1e47b7933bd6ad32165ce3614421e932f6b7c0f27b308e6accfa21'}.items():need(t.sha(t.regular_bytes(paths[name]))==pin,'Pinned helper '+name)
    load(paths['elf_metadata.py'],'halo_initializer_local').verify_manifest(im)
    need(not any('oracle' in name or 'fixture' in name or 'csr' in name or 'permutation' in name for name in paths),'No expected payload or unrelated science in package')
    return paths
'''

def bootstrap_source():
    b = load(OLD_DERIVER, 'halo_frozen_detach_deriver', OLD_DERIVER_SHA)
    b.HERE = HERE; b.JOB = JOB; b.NAMESPACE = NAMESPACE; b.STATUS = STATUS; b.CANDIDATE_SHA = CANDIDATE_SHA
    raw, contract = b.bootstrap_source()
    need(contract['outer_seconds'] == 840 and contract['deadline_utc'] == '2026-09-23T19:00:00+00:00', 'Reviewed600-second compiler/deadline')
    compile(raw, 'halo-detached-bootstrap', 'exec'); return raw, contract

def outputs():
    made = {n: pin(PARENT/n, digest).decode() for n, digest in PINS.items()}
    for name in ('control.py', 'remote.py', 'lifecycle.py'):
        s = made[name].replace('qeq-scalar-sum40x25-compile-v2-20260923', JOB)
        s = s.replace('/home/ubuntu/qeq-scalar-sum40x25-20260923-compile-v2', NAMESPACE)
        s = s.replace('scalar-sum40x25-compile-v2', SCHEMA)
        s = s.replace('PASS_COMPILED_40X25_SCALAR_SUM_MICROBENCHMARK', STATUS)
        s = s.replace('5b26e9ede402833e7be498579cb81a3d38cca5afe7f293da0f47d6dbfdabed59', CANDIDATE_SHA)
        if name in ('control.py', 'remote.py'):
            s = assign(s, 'INITIALIZER_SHA', INITIALIZER_SHA)
            s = replace_fn(s, 'verify_sources_contract', CONTRACT)
            s = s.replace('INITIALIZER_SHA='+repr(INITIALIZER_SHA)+'\n', 'INITIALIZER_SHA='+repr(INITIALIZER_SHA)+'\nARRAY_SHA='+repr(ARRAY_SHA)+'\n', 1)
        made[name] = s
    c = made['control.py']
    c = once(c, "CANDIDATE=ROOT/'continuation_research_20260923/row_owned_1d_baseline_v1/scalar_sum_40x25_v1'",
             "CANDIDATE=ROOT/'continuation_research_20260923/row_owned_1d_baseline_v1/concurrent_halo_native_v1/review-v1'")
    c = once(c, "PRIOR=ROOT/'continuation_research_20260923/row_owned_1d_baseline_v1/exact_gather_runtime_control_v1'", 'PRIOR=Path('+repr(str(PRIOR))+')')
    c = assign(c, 'PRIOR_JOB', PRIOR_JOB); c = assign(c, 'PRIOR_NAMESPACE', PRIOR_NAMESPACE)
    c = assign(c, 'PRIOR_EXPECTED_RECEIPT', PRIOR_RECEIPT)
    c = assign(c, 'INITIALIZER_HELPER_SHA', ident((HERE/'elf_metadata.py').read_bytes())['sha256'])
    c = replace_fn(c, 'package_paths', PACKAGE)
    c = once(c, "('tests-v1/result.json','candidate-source-tests','candidate-image-sharing-tests')", "('tests-v1/result.json','integration-tests-v1/result.json','candidate-source-tests','candidate-preparation')")
    c = c.replace('Guarded complete-row 1D source compile control.', 'Guarded12-owner transport-only source compile control.')
    made['control.py'] = c
    r = assign(made['remote.py'], 'PARAMS', dict(pcols=4, prows=3))
    r = assign(r, 'DETACHED_CONTRACT', bootstrap_source()[1])
    r = replace_fn(r, 'verify_sources', VERIFY)
    r = once(r, "        elf=load(ROOT/'elf_gate.py','compile_elf_gate')", "        elf=load(ROOT/'elf_gate.py','compile_elf_gate')\n        data=load(ROOT/'elf_metadata.py','compile_metadata_gate');data.verify_manifest(initializer)")
    r = once(r, "'--fabric-dims=47,27'", "'--fabric-dims=11,5'")
    r = once(r, 'fabric_width=47,offset_x=4,offset_y=1', 'fabric_width=11,offset_x=4,offset_y=1')
    r = once(r, "1<=memory['stored_compute_images']<=1000", "1<=memory['stored_compute_images']<=12")
    r = r.replace('Every stored compute image, exact40x25 params,1024-byte reserve; logical coverage pending runtime',
        'Every stored compute image, exact4x3 params,1024-byte reserve; native placement pending')
    r = once(r, "        result['status']='FAIL_POSTCOMPILE'", "        result['status']='FAIL_INITIALIZERS'\n        initialized=data.inspect_build(ROOT/'build',initializer)\n        support.write('initialized-memory.json',initialized)\n        result['status']='FAIL_POSTCOMPILE'")
    r = once(r, 'runtime_placement_verified=False,operator_static_fit_proven=True,', "runtime_placement_verified=False,transport_static_fit_proven=True,\n            metadata_initializer_status=initialized['status'],initialized_objects_checked=initialized['initialized_objects_checked'],")
    r = r.replace('One bounded ABI5 full-P2 source compile; no solver runtime.', 'One bounded12-owner transport-only compile; no runtime.')
    made['remote.py'] = r
    for name, text in made.items(): compile(text, name, 'exec')
    return {n: raw.encode() for n, raw in made.items()}

def predecessor(receipt):
    need(receipt == PRIOR_RECEIPT, 'Explicit actual acknowledged predecessor receipt')
    pd = load(PRIOR/'derive.py', 'halo_predecessor_deriver', '0a3919baf267b8442ae13e5c0334ca222ad46d0f537f2949da80f60490a734c9')
    pc = load(PRIOR/'control.py', 'halo_predecessor_control', '52f5455470ccd8e4ec6f348ecad3c772c2591c7ce7b3acf61a0558a8cd218a37')
    with bind('derive', pd): files, ancestor = pc.payload()
    intent = read(PRIOR/'attempt-v1/intent.json')['manifest']
    need(intent['files'] == {n: ident(raw) for n, raw in files.items()} and intent['remote_namespace'] == PRIOR_NAMESPACE, 'Exact predecessor package')
    result = read(PRIOR/'attempt-v1/result.json')
    need(result['status'] == 'PASS_COMPLETE_RETRIEVAL' and result['receipt_sha256'] == receipt, 'Closed predecessor retrieval')
    proof = pc.t.verify_return(PRIOR/'attempt-v1/retrieved', intent, PRIOR_JOB,
        dict(job=PRIOR_JOB, returncode=0, guard_phase='awaiting_results', shutdown_armed=False))
    need(proof['receipt_sha256'] == receipt and proof['operation_returncode'] == 0
         and proof['operation']['status'] == PRIOR_STATUS, 'Preserved clean compiler outcome')
    ack = read(PRIOR/'acknowledgement-v1/result.json')
    expected = dict(status='PASS_EXACT_RECEIPT_ACKNOWLEDGED', job=PRIOR_JOB, receipt_sha256=receipt,
        returncode=0, ssh_known_terminated=True, remote_completion_confirmed=True, all_jobs_received=True,
        exact_received_transition_only=True, acknowledged_operation_status=PRIOR_STATUS,
        acknowledged_operation_returncode=0, acknowledged_runtime_sessions=0, shutdown_timer_cancelled=True,
        final_shutdown_requested=False, final_deadline_uptime=None, live_compiler_linker_container_simulator=[])
    for name, value in expected.items(): need(type(ack.get(name)) is type(value) and ack[name] == value, 'Exact predecessor ACK '+name)
    names = ('preparation.json','attempt-v1/intent.json','attempt-v1/result.json','attempt-v1/retrieved/retrieval-manifest.json','acknowledgement-v1/result.json')
    return dict(receipt_sha256=receipt, job=PRIOR_JOB, namespace=PRIOR_NAMESPACE, operation_status=PRIOR_STATUS,
        operation_returncode=0, scientific_success_required=False, known_terminated=True, exact_ACK_verified=True,
        files={n: ident((PRIOR/n).read_bytes()) for n in names})

def qualification_paths():
    need(ident(pin(AUDIT, AUDIT_SHA))['sha256'] == AUDIT_SHA, 'Independent mapping audit')
    audit = read(AUDIT); need(audit['status'] == 'PASS_INDEPENDENT_SAVED_STRUCTURAL_AUDIT'
        and audit['plan_sha256'] == '90311ebb5c0c278ff13e316d771507fd8a62a31d38522613db9207888e34930a', 'Actual admitted large screen')
    pin(VENDOR, VENDOR_SHA)
    need(read(VENDOR)['commit'] == '06ffd5961e8d35b6324e0ebf6595fe4a5a87c2e1', 'Official SDK2.10 source provenance')
    paths = {n: HERE/n for n in ('derive.py','test_control.py','test_integration.py','elf_metadata.py','READINESS.md',
        'lifecycle.py','collector.py','tests-v1/result.json','integration-tests-v1/result.json')}
    paths.update({'candidate-source-tests': SOURCE/'tests-v2/result.json', 'candidate-preparation': SOURCE/'preparation-v1/result.json',
        'candidate-manifest': CANDIDATE/'manifest.json', 'candidate-protocol': SOURCE/'PROTOCOL.md',
        'independent-large-mapping-audit': AUDIT, 'official-SDK-source-manifest': VENDOR,
        'source-implementation-plan': BASE/'mapping_bitset_screen_v1/NATIVE_PROTOCOL_PLAN.md', 'parent-detach-deriver': OLD_DERIVER,
        'qualified-detach-adapter': BASE/'disconnect_qualification_2200_v1/adapter.py',
        'real-disconnect-test': BASE/'disconnect_qualification_2200_v1/capture-v1/result.json'})
    candidate = read(CANDIDATE/'manifest.json')
    for name, value in candidate['producer'].items():
        path = SOURCE/name; need(ident(path.read_bytes()) == value, 'Frozen preview producer '+name); paths['preview-'+name] = path
    return paths

def generate():
    made = outputs()
    need(not any((HERE/n).exists() for n in (*made, 'derivation.json', 'preparation.json')), 'Fresh compiler source controls')
    pin(CANDIDATE/'manifest.json', CANDIDATE_SHA)
    for name, raw in made.items():
        with (HERE/name).open('xb') as out: out.write(raw)
    diff = ''.join(''.join(difflib.unified_diff((PARENT/n).read_text().splitlines(True), raw.decode().splitlines(True), fromfile='scalar-parent/'+n, tofile='halo/'+n)) for n, raw in made.items())
    with (HERE/'changes.diff').open('x') as out: out.write(diff)
    with (HERE/'derivation.json').open('x') as out: json.dump(dict(status='PASS_COMPILER_SOURCE_GENERATION_ONLY',
        candidate_manifest_sha256=CANDIDATE_SHA, outputs={n: ident(raw) for n, raw in made.items()},
        compiler_calls=0, network_connections=0), out, indent=2)

if __name__ == '__main__': generate()
