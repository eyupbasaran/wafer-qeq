"""Requalify retained compiled bytes locally; preserve the original failure."""
import collections
import hashlib
import json
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
sys.path.insert(0, str(BASE))
import static_init_once as custody
import elf_initializers as parser

RECEIPT = '9358106a88f4946cd136af7168a7fd61e4388f7aa11cccea48cb3b8b3b459173'


def identity(path):
    raw = path.read_bytes()
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def need(value, message):
    if not value:
        raise ValueError(message)


def write(path, value):
    with path.open('x', encoding='utf8') as f:
        json.dump(value, f, indent=2, allow_nan=False)


def main():
    started = time.perf_counter()
    attempt = BASE / 'preloaded-compile-v1'
    root = attempt / 'retrieved'
    result = json.loads((attempt / 'result.json').read_text())
    intent = json.loads((attempt / 'intent.json').read_text())
    need(identity(root / 'retrieval-manifest.json')['sha256'] == RECEIPT == result['receipt_sha256'],
         'Exact preserved failed-operation receipt')
    complete = dict(job=result['job'], returncode=result['operation_returncode'],
                    guard_phase='awaiting_results', shutdown_armed=False)
    verified = custody.verify_return(root, intent['manifest'], result['job'], complete)
    need(result['status'] == 'PASS_COMPLETE_RETRIEVAL' and result['returncode'] == 0
         and verified['receipt_sha256'] == RECEIPT and verified['operation_returncode'] == 2,
         'Authenticated complete retrieval of the failed qualification operation')
    operation = verified['operation']
    need(operation['status'] == 'FAIL_EXACT_INITIALIZERS'
         and operation['error'] == "ValueError('All nine matrix object symbols required')"
         and operation['compile_invocations'] == 1 and operation['runtime_sessions_requested'] == 0
         and operation['scientific_entrypoints'] == 0, 'Preserved original failure and compiler-only scope')
    process = json.loads((root / 'logs/compile.status.json').read_text())
    need(process['returncode'] == 0 and process['known_terminated'] is True,
         'Successful actual compiler process with resolved custody')
    manifest_path = root / 'initializer-manifest.json'
    need(identity(manifest_path) == identity(BASE / 'preloaded_v1/initializer-manifest.json'),
         'Unchanged frozen matrix initializer manifest')
    manifest = json.loads(manifest_path.read_text())
    proof = parser.inspect_build(root / 'build', manifest)
    write(HERE / 'initialized-memory.json', proof)
    spellings = collections.Counter(obj['elf_symbol_name'] for image in proof['images']
                                    for obj in image['objects'].values())
    certificate = dict(status='PASS_LOCAL_REQUALIFIED_COMPILED_MATRIX_STORAGE_V2',
          original_compile_receipt_sha256=RECEIPT, original_operation=operation,
          original_operation_returncode=2, original_compiler_returncode=0,
          original_failure_preserved=True, compile_invocations=0, runtime_sessions=0,
          scientific_entrypoints=0, simulator_executed=False,
          initializer_manifest=identity(manifest_path), input_arrays_sha256=parser.INPUT_SHA,
          original_inspector=identity(root / 'elf_initializers.py'),
          corrected_inspector=identity(HERE / 'elf_initializers.py'),
          corrected_proof=identity(HERE / 'initialized-memory.json'),
          compute_images=proof['compute_images'], logical_elements_checked=proof['logical_elements_checked'],
          matrix_bytes_checked=proof['matrix_bytes_checked'], symbol_spelling_counts=dict(spellings),
          correction='Only bare matrix names or exact CSL base-address symbol spelling are normalized; duplicate objects remain rejected.',
          runtime_placement_verified=False, numerical_operator_qualified=False,
          wall_seconds=time.perf_counter()-started)
    write(HERE / 'storage-certificate.json', certificate)
    print(json.dumps(certificate, indent=2), flush=True)


if __name__ == '__main__':
    main()
