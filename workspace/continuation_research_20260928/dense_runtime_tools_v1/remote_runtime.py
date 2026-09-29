"""Source generator for the future ABI27 supervisor; importing never runs it."""
import ast
import hashlib
from pathlib import Path

BASE = Path(__file__).resolve().parents[2]/'continuation_research_20260926/runtime_control_tools_v2/remote_runtime.py'
BASE_SHA = 'bd29d0ae7872785b2a526656355bc9b8ca278b3fbe83e7ba4a456f884a68f4fc'


def once(source, old, new):
    if source.count(old) != 1: raise ValueError('Unique ABI27 supervisor anchor '+old)
    return source.replace(old,new,1)


def function(source, name, replacement):
    rows=source.splitlines(keepends=True)
    matches=[n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name==name]
    if len(matches)!=1: raise ValueError('One inherited function '+name)
    node=matches[0]
    return ''.join(rows[:node.lineno-1])+replacement.rstrip()+'\n'+''.join(rows[node.end_lineno:])


def render(helper_pins):
    """Return self-contained source bytes only; do not execute old/new main."""
    raw=BASE.read_bytes()
    if BASE.is_symlink() or hashlib.sha256(raw).hexdigest()!=BASE_SHA: raise ValueError('Pinned dense supervisor source')
    if set(helper_pins)!={'window','provenance','reader','abi27_contract','process_support','elf_gate'}:
        raise ValueError('Closed authenticated supervisor helpers')
    if any(not isinstance(v,str) or len(v)!=64 for v in helper_pins.values()):
        raise ValueError('Freeze every helper before source rendering')
    source=raw.decode()
    source=function(source,'bounds',"def bounds(runtime_seconds):\n    return module('window').bounds(runtime_seconds)\n")
    source=function(source,'module','''def module(name):
    need(name in AUTHENTICATED_HELPERS, 'Closed helper module name')
    path=ROOT/(name+'.py')
    need(path.is_file() and not path.is_symlink(), 'Regular helper source')
    before=path.stat(); raw=path.read_bytes(); after=path.stat()
    need(before.st_nlink==1 and (before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns)==
         (after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns) and
         ident(raw)['sha256']==AUTHENTICATED_HELPERS[name], 'Authenticated helper before execution')
    spec=importlib.util.spec_from_file_location(name,path)
    value=importlib.util.module_from_spec(spec);sys.modules[name]=value
    exec(compile(raw,str(path),'exec'),value.__dict__)
    return value
''')
    source=function(source,'verify_session',"def verify_session(value, manifest):\n    proof=module('provenance')\n    return proof.verify_session(ROOT,manifest)\n")
    edits=[
        ('H_applications_max=2, input_H2D_max=2, geometry=[40,25]', 'H_applications_max=400, input_H2D_max=1, geometry=[40,25]'),
        ('full_solver_executed=False', 'full_solver_requested=True, scientific_acceptance_proven=False'),
        ('signal.alarm(5580)', 'signal.alarm(180)'),
        ("manifest['schema'] == 'matched-operator3000-runtime-v1'", "manifest['schema'] == 'dense-abi27-future-runtime-v1'"),
        ("manifest['H_applications_max'] == 2", "manifest['H_applications_max'] == 400"),
        ("manifest['input_H2D_max'] == 2", "manifest['input_H2D_max'] == 1"),
        ("ROOT/'provenance/compile-memory.json'", "ROOT/'scientific/admission/static-memory-replay.json'"),
        ("ROOT/'driver.py'", "ROOT/'scientific/portable/driver.py'"),
        ("ROOT/'fixture'", "ROOT/'scientific/fixture'"),
        ("ROOT/'admission.json'", "ROOT/'scientific/admission/admission.json'"),
        ("manifest['files']['admission.json']['sha256']", "manifest['files']['scientific/admission/admission.json']['sha256']"),
        ("verify_session(driver,manifest['arm'])", "verify_session(driver,manifest)"),
        ("status='PASS_MATCHED3000_TWO_H_READBACK_ONLY'", "status='PASS_ABI27_RESIDENT_READBACK_ONLY'"),
    ]
    for old,new in edits:source=once(source,old,new)
    if source.count("ROOT/'build'")!=3:raise ValueError('Three inherited build paths')
    source=source.replace("ROOT/'build'","ROOT/'scientific/build'")
    source=once(source,"proof.validate(ROOT,manifest)",'''proof.validate(ROOT,manifest)
        operation_policy=module('window')
        authorized,_=operation_policy.validate((ROOT/'authorization.json').read_bytes(),manifest['window_sha256'],time.time(),False)
        need(authorized['not_before_epoch']<=time.time(),'Authorized future operation has started')
        need(manifest['deadline_epoch']-time.time()>BOUNDS['runner_seconds'], 'Runner fits current authenticated future deadline')''')
    source=source.replace('"""One prequalified 3000-row, two-H simulator entry; no compilation or oracle."""',
        '"""One future explicitly authorized ABI27 cold solve; readback success is not numerical acceptance."""')
    source='AUTHENTICATED_HELPERS='+repr(dict(helper_pins))+'\n'+source
    ast.parse(source)
    return source.encode()
