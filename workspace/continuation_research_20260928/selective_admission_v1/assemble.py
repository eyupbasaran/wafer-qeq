"""Local-only ABI30 actual compile admission join, derived from pinned ABI29.

Root invokes this only after each real compile, full retrieval, receipt ACK and
independent all35 static audit. It cannot launch a compiler, simulator or SSH.
No reference charges are read or copied. Each output directory must be fresh.
"""
import hashlib
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_PARENT = _HERE.parent / 'cho105_admission_v1/assemble.py'
_PARENT_SHA = '6af97e13deeaE4df5bc58376587ad889a2be46e39dcff226fd738416a8a1c1ff'.lower()
FIXED_PINS = {
    'adapter': '449c59bf8c95503ce4a0b825341cc37481a1a10edfac48a4d99854f3bf6619d7',
    'controller': '21d4fc368691f9d4ac09c7460babb54f30ca3522db1d89c88de35a28d6b6cf11',
    'source': 'a71babaf38811cea398f2726d0ad8771fb08b507fa7d22f1ee8018a3bfb2d64e',
    'contract': '19819a1031d56eb82a52b17a4d9433b746607a4cb4466533f8ca2aa07910f58f',
    'static_producer': 'd4069a7874cc295cd7a498cf959e8da597faa9aeca3d1ebbf2758145d91c5132',
}
MANIFEST_PINS = {
    0: '41a74ad6e31f2936263ad69838aec0be3c266dbb1afa3f095031bc374c3d1f33',
    1: 'fbdc3a3cccf67fbbc19196d3992386eb51b8fbad73efb9591d2f80133da93d18',
}
CANDIDATE_NAMES = {0: 'candidate-allcomp-v1', 1: 'candidate-selective-v1'}
POLICY_NAMES = {0: 'allcomp', 1: 'selective'}


def adapted_source():
    raw = _PARENT.read_bytes()
    if _PARENT.is_symlink() or hashlib.sha256(raw).hexdigest() != _PARENT_SHA:
        raise ValueError('Preserved actual ABI29 admission assembler changed')
    code = raw.decode().split("\nif __name__ == '__main__':", 1)[0]
    begin = code.index('PINS = {')
    end = code.index('\n\n\ndef need(', begin)
    code = code[:begin] + code[end:]
    edits = [
        ('def assemble(output):',
         '''def assemble(output, policy, compile_root, static_path, static_sha, receipt_sha, ack_sha):
    need(type(policy) is int and policy in (0, 1), 'Explicit typed expected policy')
    for value in (static_sha, receipt_sha, ack_sha, FIXED_PINS['static_producer']):
        need(isinstance(value, str) and len(value) == 64 and all(c in '0123456789abcdef' for c in value),
             'Frozen external evidence and producer hash required')
    PINS = dict(FIXED_PINS, manifest=MANIFEST_PINS[policy], static=static_sha, receipt=receipt_sha, ack=ack_sha)
    candidate_folder = WINDOW/'selective_accumulation_v1'/CANDIDATE_NAMES[policy]'''),
        ("    compile_root = WINDOW/'cho105_compile_v1'\n", ''),
        ("adapter = load(WINDOW/'cho105_compile_tools_v1/adapter.py', 'cho105_admission_adapter', PINS['adapter'])",
         "need(ident(raw(WINDOW/'selective_compile_tools_v1/control.py'))['sha256'] == PINS['controller'], 'Exact compiler controller')\n    adapter = load(WINDOW/'selective_compile_tools_v1/adapter.py', 'cho105_selective_admission_adapter', PINS['adapter'])\n    adapter.configure(policy)"),
        ("need(receipt['job'] == manifest['job'] == 'qeq-cho105resident-compile-v1-20260928', 'Actual compile job')",
         "need(receipt['job'] == manifest['job'] == 'qeq-cho105policy-'+POLICY_NAMES[policy]+'-compile-v1-20260928', 'Actual policy compile job')\n    need(type(manifest['accumulation_policy']) is int and manifest['accumulation_policy'] == policy and\n         manifest['namespace'] == '/home/ubuntu/qeq-cho105policy-'+POLICY_NAMES[policy]+'-20260928-compile-v1' and\n         manifest['runtime_inputs_packaged'] is False, 'Exact policy namespace; no runtime fixture package')"),
        ("static = record('static-audit.json', WINDOW/'cho105_review_v1/elf-audit-v2/result.json', PINS['static'])",
         "static = record('static-audit.json', static_path, PINS['static'])"),
        ("source = record('source-review.json', WINDOW/'cho105_review_v1/source-review-v1.json', PINS['source'])",
         "source = record('source-review.json', WINDOW/'selective_accumulation_review_v1/source-review-v1.json', PINS['source'])"),
        ("WINDOW/'cho105_review_v1/audit_elf_v2.py'", "WINDOW/'selective_review_v1/audit_elf_v2.py'"),
        ("static['status'] == 'PASS_LOCAL_CHO105_ALL35_INITIALIZED_ELF_STATIC_AUDIT' and",
         "static['schema'] == 'cho105-selective-static-audit-v1' and\n         static['status'] == 'PASS_LOCAL_CHO105_POLICY_ALL35_INITIALIZED_ELF_STATIC_AUDIT' and\n         type(static['abi']) is int and static['abi'] == 30 and\n         type(static['accumulation_policy']) is int and static['accumulation_policy'] == policy and\n         static['compiler_params'] == manifest['params'] and\n         all(type(v) is int for v in static['compiler_params'].values()) and\n         static['arith_status_objects'] == 35 and static['arith_status_bytes_per_image'] == 32 and\n         static['all_arith_status_initializers_zero'] is True and"),
        ("need(source['status'] == 'PASS_INDEPENDENT_ABI29_SOURCE_COMPILE_ONLY_REVIEW' and\n         source['candidate_manifest_sha256'] == PINS['manifest'] and source['rows'] == 105 and\n         source['owners'] == 35 and source['source_files'] == 44, 'Independent source proof')",
         "need(source['schema'] == 'cho105-selective-source-review-v1' and\n         source['status'] == 'PASS_INDEPENDENT_SOURCE_ONLY' and source['abi'] == 30 and\n         source['source_manifest_sha256_by_policy'] == {str(k): v for k, v in MANIFEST_PINS.items()} and\n         source['rows'] == 105 and source['owners'] == 35 and source['source_files'] == 44 and\n         source['matrix_nnz'] == 4239 and source['source_only'] is True and\n         source['compiler_executed'] is False and source['native_execution'] is False, 'Independent paired source proof')"),
        ("'Static proof bound to actual closed source/build trees')",
         "'Static proof bound to actual closed source/build trees')\n    need(sources == source['common_source_inventory'] and\n         type(candidate['policy_id']) is int and candidate['policy_id'] == policy and candidate['abi'] == 30 and\n         candidate['compiler_params'] == manifest['params'], 'Common source and distinct compiled policy join')"),
        ("need(operation['static_memory_end'] == static['max_low_memory_end'] == 42032 and\n         operation['max_low_load_end'] == static['max_low_load_end'] == 42032, 'Matching actual reserve')",
         "need(type(static['max_low_memory_end']) is int and type(static['max_low_load_end']) is int and\n         operation['static_memory_end'] == static['max_low_memory_end'] and\n         operation['max_low_load_end'] == static['max_low_load_end'] and\n         0 < static['max_low_memory_end'] <= 48128 and 0 < static['max_low_load_end'] <= 48128, 'Matching actual policy image reserve')"),
        ("contract = load(WINDOW/'cho105_portable_v1/contract.py', 'cho105_admission_contract',\n                    'bc8ec32d4b6f4d1c9bf4b00ca8a4dbad6942b7dc16601d5a04b04ddd08d7d05b')",
         "contract = load(WINDOW/'selective_portable_v1/contract.py', 'cho105_selective_admission_contract', PINS['contract'])\n    need(manifest['params'] == contract.params(policy), 'Exact portable and compiler policy parameters')"),
        ("result = dict(schema='cho105-sdk-resident-compile-admission-v1', status='PASS_ACTUAL_COMPILE_ADMISSION', arm='sdk', abi=29,",
         "result = dict(schema='cho105-sdk-selective-compile-admission-v1', status='PASS_ACTUAL_COMPILE_ADMISSION', arm='sdk', abi=30,\n        accumulation_policy=policy, compiler_params=contract.params(policy),"),
        ("stored_compute_images=35, stored_auxiliary_images=14, initialized_matrix_objects=315,\n        all_initializers_verified=True",
         "stored_compute_images=35, stored_auxiliary_images=14, initialized_matrix_objects=315,\n        arith_status_objects=35, arith_status_bytes_per_image=32, all_arith_status_initializers_zero=True,\n        all_initializers_verified=True"),
        ("max_low_memory_end=42032, max_low_load_end=42032, build_inventory=build, source_inventory=sources,",
         "max_low_memory_end=static['max_low_memory_end'], max_low_load_end=static['max_low_load_end'], build_inventory=build, source_inventory=sources,"),
        ("raw(WINDOW/'cho105_resident_v1/candidate-v1'/name)", "raw(candidate_folder/name)"),
        ('contract.check_admission(result)', 'contract.check_admission(result, policy)'),
    ]
    for before, after in edits:
        if code.count(before) != 1:
            raise ValueError('Unique inherited admission adaptation: ' + before)
        code = code.replace(before, after, 1)
    return code


exec(compile(adapted_source(), str(_PARENT) + '::abi30-policy', 'exec'), globals())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--accumulation-policy', type=int, choices=(0, 1), required=True)
    for name in ('compile-root', 'static-audit', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    for name in ('static-audit-sha256', 'receipt-sha256', 'ack-sha256'):
        parser.add_argument('--' + name, required=True)
    args = parser.parse_args()
    print(json.dumps(assemble(args.output, args.accumulation_policy, args.compile_root, args.static_audit,
                              args.static_audit_sha256, args.receipt_sha256, args.ack_sha256)))


if __name__ == '__main__':
    main()
