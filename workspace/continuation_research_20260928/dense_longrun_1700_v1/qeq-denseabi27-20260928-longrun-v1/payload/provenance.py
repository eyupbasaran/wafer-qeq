"""ABI27 outer custody checks; local numerical producers never run remotely."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import stat
import sys
import time

PINS = {
    'abi27_contract': 'fc1300ae26e16fc2dafb785efa271e0c507562411d63da25a2c004b5cff83f46',
    'window': '289b6e9ad0c7066479a7e42c0bb5fe8225fe2434db3a5c8aef289da08eb3cb99',
    'reader': 'd15fc55f563180a4e4fbd7fa09ee814c9159351d8ed49f86f339d4488b3916b6',
    'process_support': '6fc94275189a1a6b2623d43df3e45a186ea3f0e7c0228bd18f4ff793f4d2b1ef',
    'elf_gate': '49df3b3eaf1e47b7933bd6ad32165ce3614421e932f6b7c0f27b308e6accfa21',
}
ENVELOPE = {'abi27_contract.py','window.py','reader.py','process_support.py','elf_gate.py',
            'provenance.py','remote_runtime.py','authorization.json','provenance-binding.json'}
MANIFEST_KEYS = set('''schema kind arm params namespace job boot_id instance_id deadline_epoch guard_sha256 bounds
compile_invocations runtime_sessions start_entrypoints_max H_applications_max input_H2D_max automatic_retry
compile_job compile_namespace compile_receipt_sha256 window_sha256 provenance_binding_sha256
local_package_verification files'''.split())


def need(ok, label):
    if not ok: raise ValueError(label)


def ident(raw): return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def authenticated_module(root, name):
    """Small bootstrap loader; authenticate bytes before reader/validator exec."""
    need(name in PINS and type(PINS[name]) is str and len(PINS[name]) == 64, 'Reviewed helper freeze required')
    path = Path(root)/ (name+'.py')
    need(path.is_absolute(), 'Explicit absolute helper root')
    for ancestor in (path, *path.parents):
        s = ancestor.lstat()
        need(not stat.S_ISLNK(s.st_mode) and not getattr(s,'st_file_attributes',0)&0x400, 'No helper reparse/symlink ancestors')
    before = path.stat()
    need(stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and before.st_size <= 2*1048576, 'Bounded single-link helper')
    with path.open('rb') as handle:
        opened = os.fstat(handle.fileno())
        need((opened.st_dev,opened.st_ino,opened.st_size,opened.st_mtime_ns) ==
             (before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns), 'Helper opened identity')
        raw = handle.read(2*1048576+1); after = os.fstat(handle.fileno())
    ending = path.stat()
    need((before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns) ==
         (after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns) ==
         (ending.st_dev,ending.st_ino,ending.st_size,ending.st_mtime_ns) and
         len(raw) == before.st_size and ident(raw)['sha256'] == PINS[name], 'Stable authenticated helper source')
    spec=importlib.util.spec_from_file_location('dense27_outer_'+name,path)
    module=importlib.util.module_from_spec(spec); sys.modules[spec.name]=module
    exec(compile(raw,str(path),'exec'),module.__dict__)
    return module


def validate(root, manifest):
    """Remote checks exact bytes and prior local proof metadata, not producer code."""
    root=Path(root)
    c=authenticated_module(root,'abi27_contract'); reader=authenticated_module(root,'reader')
    policy=authenticated_module(root,'window')
    need(type(manifest) is dict and set(manifest)==MANIFEST_KEYS, 'Closed ABI27 outer manifest')
    need(manifest['schema']=='dense-abi27-future-runtime-v1' and manifest['kind']=='runtime' and manifest['arm']=='dense', 'ABI27 dense-only envelope')
    need(c.same_json(manifest['params'],dict(pcols=40,prows=25)), 'Exact1000-owner parameters')
    c.inventory(manifest['files'],2056)
    with reader.MappedReader(root,[(name,name) for name in ENVELOPE]) as outer:
        for name in outer.names:
            need(ident(outer.read_blob(name)) == manifest['files'][name], 'Exact wrapper bytes '+name)
        for name,pin in PINS.items():
            need(manifest['files'][name+'.py']['sha256']==pin, 'Fixed authenticated helper '+name)
        authorization=outer.read_blob('authorization.json')
        a,b=policy.validate(authorization,manifest['window_sha256'],time.time(),False)
        binding=outer.read_blob('provenance-binding.json')
        t=c.trust_document(binding,manifest['provenance_binding_sha256'])
        need(manifest['provenance_binding_sha256']==a['provenance_binding_sha256'] and
             t['admission']['sha256']==policy.ADMISSION_SHA, 'Explicit exact authorization/admission/binding join')
        for key in ('job','namespace','boot_id','instance_id','deadline_epoch','guard_sha256'):
            need(type(manifest[key]) is type(a[key]) and manifest[key]==a[key], 'Current authorized operation '+key)
        need(c.same_json(manifest['bounds'],b), 'All timing/resource layers derive from same operation')
    for key,value in dict(compile_invocations=0,runtime_sessions=1,start_entrypoints_max=1,H_applications_max=400,input_H2D_max=1).items():
        c.integer(manifest[key],value,key)
    need(manifest['automatic_retry'] is False, 'No scientific retry')
    with reader.TreeReader(root/'scientific') as scientific:
        admission_raw=scientific.read_blob('admission/admission.json')
        admitted=c.admission(admission_raw,t)
        expected={'admission/admission.json':t['admission'],'candidate-manifest.json':t['source_manifest'],
            'portable/FREEZE.json':t['portable_freeze'],'portable/driver.py':t['producer_identities']['driver'],
            'portable/contract.py':t['producer_identities']['contract']}
        for prefix,values in (('source/',admitted['source_inventory']),('build/',admitted['build_inventory']),('admission/',admitted['evidence_files'])):
            expected.update({prefix+n:p for n,p in values.items()})
        for name,sha in [('manifest.json',c.FIXTURE_SHA),('inputs.npz',c.INPUT_SHA),('initialization.npz',c.INIT_SHA)]:
            value=ident(scientific.read_blob('fixture/'+name)); need(value['sha256']==sha,'Exact method-only fixture')
            expected['fixture/'+name]=value
        need(len(expected)==2047 and set(scientific.names)==set(expected), 'Closed2047 scientific files')
        need(set(manifest['files'])==ENVELOPE|{'scientific/'+n for n in expected}, 'Closed scientific/envelope union')
        for name,value in expected.items():
            need(ident(scientific.read_blob(name))==value==manifest['files']['scientific/'+name], 'Actual source/build/input evidence '+name)
        candidate=c.closed_json(scientific.read_blob('candidate-manifest.json'))
        need(c.same_json(candidate['sources'],admitted['source_inventory']) and candidate['arm']=='dense' and
             candidate['cold_start'] is True, 'Original cold source tree')
        freeze=c.closed_json(scientific.read_blob('portable/FREEZE.json'))
        need(c.same_json(freeze,{n+'.py':t['producer_identities'][n] for n in ('driver','contract')}),'Frozen portable source pair')
    for key in ('compile_job','compile_namespace','compile_receipt_sha256'):
        need(manifest[key]==admitted[key], 'Preserved compile custody '+key)
    local=manifest['local_package_verification']
    expected_local=dict(status='PASS_ABI27_SCIENTIFIC_PAYLOAD_BYTES_ONLY',files=2047,admission=t['admission'],
        source_manifest=t['source_manifest'],runtime_authorized=False,runtime_launched=False,native_execution_proven=False,full_solver_qualified=False)
    need(c.same_json(local,expected_local),'Root-bound local producer check metadata')
    return dict(status='PASS_ABI27_OUTER_PACKAGE_BYTES_ONLY',stored_compute_images=1000,stored_auxiliary_images=14,
        local_producer_sources_replayed_remotely=False,remote_numerical_code_loaded=False,
        full_runtime_CSR_persistence_verified=False,native_execution_proven=False,full_solver_qualified=False)


def verify_session(root,manifest):
    root=Path(root); c=authenticated_module(root,'abi27_contract'); reader=authenticated_module(root,'reader')
    with reader.MappedReader(root,[('admission','scientific/admission/admission.json'),
                                  ('binding','provenance-binding.json')]) as proofs:
        with reader.TreeReader(root/'output') as output:
            return c.verify_session(output.names,output.read_blob,proofs.read_blob('admission'),
                proofs.read_blob('binding'),manifest['provenance_binding_sha256'])
