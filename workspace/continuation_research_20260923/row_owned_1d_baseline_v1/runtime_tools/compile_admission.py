"""Admit the completed row-owned CSR compile and exact VM-on acknowledgement."""
import hashlib
import types
from pathlib import Path

HERE = Path(__file__).resolve().parent
PARENT = HERE.parents[1] / 'matched_ordinary_checkpoint_screen_v1/compile_evidence.py'
PARENT_SHA = 'b36d2cfc864856489470b07d8e564b817176f0d02e4b7b49bb05284e4e960f28'
BASE = HERE.parent / 'compile_control_v2'
CANDIDATE_SHA = '3f75ffd76a38a3afec74a645707a559e56523c1ccf3d204736199daa55a6ac98'
ACTUAL_RECEIPT_SHA = '9299a5ad7230ff95c1f87522754f053126683a254948fc255a9509eaf5c66d55'

def adapted():
    raw = PARENT.read_bytes()
    if hashlib.sha256(raw).hexdigest() != PARENT_SHA:
        raise ValueError('Pinned matched compile-admission source')
    text = raw.decode()
    for old, new in [
        ('PASS_FULL3000_COMPILED_PERMUTED_MATRIX_INITIALIZERS', 'PASS_FULL3000_COMPILED_ROW_OWNED_CSR_INITIALIZERS'),
        ('==3108000', '==2624000'), ('==8976000', '==7876000'),
        ("len(candidate['sources'])==1009", "len(candidate['sources'])==1004"),
        ('PASS_EXACT_MATCHED_COMPILE_AND_ACK', 'PASS_EXACT_ROW_OWNED1D_COMPILE_AND_ACK'),
    ]:
        if text.count(old) != 1:
            raise ValueError('One exact admission adaptation: ' + old)
        text = text.replace(old, new)
    value = types.ModuleType('row_owned1d_compile_admission_preserved')
    value.__file__ = str(PARENT)
    exec(compile(text, str(PARENT) + ':row-owned1d', 'exec'), value.__dict__)
    value.BASE = BASE
    value.ROOT = BASE / 'attempt-v1/retrieved'
    value.CANDIDATE_SHA = CANDIDATE_SHA
    value.JOB = 'qeq-row-owned1d-spmv-compile-v2-20260923'
    value.NAMESPACE = '/home/ubuntu/qeq-row-owned1d-spmv-20260923-compile-v2'
    value.STATUS = 'PASS_COMPILED_ROW_OWNED1D_OPERATOR'
    return value

def require_completed_compile(expected):
    if expected != ACTUAL_RECEIPT_SHA:
        raise ValueError('Explicit actual completed 1D receipt required')
    value = adapted()
    result = value.require_completed_compile(expected)
    op = value.read(value.ROOT / 'operation.json')
    ack = value.read(BASE / 'acknowledgement-v1/result.json')
    value.need(op['scientific_entrypoints'] == 0 and op['full_solver_executed'] is False
        and op['full_solver_fit'] is False and op['static_reserve_bytes'] == 1024
        and op['matrix_initializer_status'] == 'PASS_FULL3000_COMPILED_ROW_OWNED_CSR_INITIALIZERS'
        and op['input_arrays_sha256'] == '5f28a2e26c6dab624caf5b054f5409a27434cd5cfd3727643b74837b1fa92d7a'
        and not op['automatic_retry'] and not op['cleanup'] and not op['shutdown_requested'],
        'Exact compile-only CSR operation scope')
    value.need(ack['acknowledged_runtime_sessions'] == 0 and ack['retry'] is False
        and ack['live_compiler_linker_container_simulator'] == [], 'No unresolved SDK process or runtime')
    result.update(full_solver_fit=False, numerical_correctness_proven=False, performance_claimed=False)
    return result
