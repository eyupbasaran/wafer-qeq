"""Admit the completed row-owned CSR compile and exact VM-on acknowledgement."""
import hashlib
import types
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
PARENT = HERE.parents[1] / 'matched_ordinary_checkpoint_screen_v1/compile_evidence.py'
PARENT_SHA = 'b36d2cfc864856489470b07d8e564b817176f0d02e4b7b49bb05284e4e960f28'
BASE = HERE.parent / 'chunked_product_recovery_compile_v1'
CANDIDATE_SHA = 'cbc3c64b1a156761974d2a7e106a47296753a2a11e21b404c085317fb84b0208'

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
    value.JOB = 'qeq-row-owned1d-chunked-product-recovery-compile-v1-20260923'
    value.NAMESPACE = '/home/ubuntu/qeq-row-owned1d-chunked-product-recovery-20260923-compile-v1'
    value.STATUS = 'PASS_COMPILED_ROW_OWNED1D_CHUNKED_PRODUCT_OPERATOR'
    return value

def require_completed_compile(expected):
    if not isinstance(expected,str) or re.fullmatch('[0-9a-f]{64}',expected) is None:
        raise ValueError('Explicit actual completed chunked-product receipt required')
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
