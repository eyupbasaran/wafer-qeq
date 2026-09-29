"""Derive fresh compact one-thread tools; no remote execution.

The generated transport factory still requires a passing full one-thread
comparison and acknowledgement. Scientific two-update scope stays unchanged.
"""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent

def sha(raw): return hashlib.sha256(raw).hexdigest()

def replace(text, old, new, count=1):
    if text.count(old) != count: raise ValueError('Exact variant anchor: ' + old)
    return text.replace(old, new)

def derive():
    raw = (HERE / 'compact_driver_t2.py').read_bytes()
    if sha(raw) != '6219e1373807d3a7968eeed1a841251fb98db75e1d2e07079dbedb0a8718c249':
        raise ValueError('Pinned tested compact source')
    return replace(raw.decode(), 'simfab_numthreads=2', 'simfab_numthreads=1').encode()

def sources():
    driver = derive()
    tests = (HERE / 'test_compact.py').read_text()
    tests = replace(tests, 'compact_driver_t2.py', 'compact_driver_t1.py', 2)
    tests = replace(tests, 'test_pilot_driver_t2.py', 'test_pilot_driver_t1.py')
    tests = replace(tests, 'prepare_compact.py', 'prepare_compact_thread1.py')
    factory = (HERE / 'prepare_compact_transport.py').read_text()
    for old, new, count in [
        ('thread-2', 'thread-1', 1), ('threads2', 'threads1', 3), ('compact2', 'compact1', 3),
        ('comparison-t2-v1', 'comparison-t1-v1', 2), ('runtime_t2_v1', 'runtime_t1_v1', 6),
        ('runtime_compact_t2_v1', 'runtime_compact_t1_v1', 1),
        ('compact_driver_t2.py', 'compact_driver_t1.py', 2),
        ('pilot_driver_t2.py', 'pilot_driver_t1.py', 1),
        ('full_t2_comparison_sha256', 'full_t1_comparison_sha256', 1),
        ('t2_acknowledgment_sha256', 't1_acknowledgment_sha256', 1),
        ('6219e1373807d3a7968eeed1a841251fb98db75e1d2e07079dbedb0a8718c249', sha(driver), 1),
        ('477c0a53eec0f8c52819d01389a42beba3610d397319a22c73b5fe9794b19802',
         '9db0a5441b96e401736e0aa70dd15ff6ab8f8c400d28f24168a96b16dfcbd4d3', 1),
        ('a366b0216bfb2ccca52c778d4af1751d3ddad60508f1864b363a203567fae84d',
         '7acb60bf7ea291613d6b036c24909a5a5584c8dab191eb419539be755ea628d5', 1),
        ('3a3178d37324ec57de65e7d0aa8af36ee6d1420aabd0b81749740bec7d8eea13',
         'ae2bfb652c11a4f53461504d747a9a1450b72df7e13900bf4f32cfe2ca068193', 1),
        ('94cccbcd30cbe189f5b6f595a3d6477d2e3524bc279d14c25334808d7986edcf',
         'b47d74b99acdde06a1e1d9235d2b0cc53243c2790b9c2f934bc170a8eeb87ba4', 1),
    ]: factory = replace(factory, old, new, count)
    for old, new in [('Full t2','Full t1'),('full t2','full t1'),('Exact t2','Exact t1'),
                     ('Frozen t2','Frozen t1'),('Same t2','Same t1')]:
        factory = factory.replace(old,new)
    comparison = (HERE / 'compare_compact.py').read_text()
    for old, new, count in [
        ('comparison-compact-v1', 'comparison-compact1-v1', 1),
        ('runtime_t2_v1', 'runtime_t1_v1', 1),
        ("/runtime-v1',2)", "/runtime-v1',1)", 1),
        ('runtime_compact_t2_v1', 'runtime_compact_t1_v1', 1),
        ("stats['threads']==2", "stats['threads']==1", 1),
        ("cfg['threading']['numThreads']==2", "cfg['threading']['numThreads']==1", 1),
        ('Same 2-thread', 'Same 1-thread', 1), ('comparison-t2-v1', 'comparison-t1-v1', 1),
        ('threads=2', 'threads=1', 1),
        ('threads2_full_runtime_seconds', 'threads1_full_runtime_seconds', 1),
        ('threads2_compact_runtime_seconds', 'threads1_compact_runtime_seconds', 1),
    ]: comparison = replace(comparison, old, new, count)
    result = {'compact_driver_t1.py':driver, 'test_compact_t1.py':tests.encode(),
              'prepare_compact_transport_t1.py':factory.encode(),
              'compare_compact_t1.py':comparison.encode()}
    for name, raw in result.items(): compile(raw, name, 'exec')
    return result

def main():
    files = sources()
    names = list(files) + ['compact-thread1-derivation.json']
    if any((HERE / name).exists() for name in names): raise ValueError('Fresh files only')
    for name, raw in files.items():
        with (HERE / name).open('xb') as stream: stream.write(raw)
    result = dict(status='PASS_COMPACT_THREAD1_SOURCE_PREPARED_NOT_EXECUTED',
        network_connections=0, compiler_invocations=0, simulator_sessions=0,
        full_reference_required=True, compact_is_full_qualification=False,
        files={name:dict(bytes=len(raw),sha256=sha(raw)) for name,raw in files.items()})
    with (HERE / names[-1]).open('x') as stream: json.dump(result, stream, indent=2)
    print(json.dumps(result, indent=2))

if __name__ == '__main__': main()
