"""Pure root-consumable ABI27 mapping/provenance builder; no filesystem or CLI.

Authenticate this source before importing. Root supplies the exact preserved
admission bytes. Returned provenance is not a window, intent or launch authority.
"""
import hashlib
import json
from pathlib import PurePosixPath
import re

I = 'continuation_research_20260926/resident_integration_v1'
R = I+'/dense_compile_v1/retrieval-v1/retrieved'
P = I+'/portable-v1'
A = 'continuation_research_20260928/dense_admission_tools_v1/admission-v1'
V2 = 'continuation_research_20260926/experiment_control_v2'
ADMISSION_PATH = A+'/admission.json'
ADAPTER_PATH = 'continuation_research_20260928/dense_runtime_tools_v1/adapter.py'
CONTRACT_PATH = 'continuation_research_20260928/dense_runtime_contract_v1/contract.py'
READER_PATH = 'continuation_research_20260928/dense_payload_reader_v1/reader.py'
ADMISSION_PIN = (297807, 'b03119a35a18662d3266cf237ad3048d60cbfb104b73fcbfa7eb1bc190bd0ef6')
ADAPTER_PIN = (19856, '0108d324782116a5b22d3e806cfa15d69e53953db94f0b354e60eafe2d3e9dd6')
CONTRACT_PIN = (22139, 'fc1300ae26e16fc2dafb785efa271e0c507562411d63da25a2c004b5cff83f46')
READER_PIN = (11341, 'd15fc55f563180a4e4fbd7fa09ee814c9159351d8ed49f86f339d4488b3916b6')
SOURCE_PIN = (1334346, '885fe7371ac39b627291964b5394a04ba851fc425fe98e7e962b6c5e39b1e609')
FREEZE_PIN = (249, 'f1e68d7e7612e6b619e6f60d111fcb4e87cd9322810c7b7688142c7585ae7c65')
ASSEMBLER_PATH = 'continuation_research_20260928/dense_admission_tools_v1/assemble.py'
ASSEMBLER_PIN = (28376, '44f05a75b9e933dbdaeb5845e85d534c372f327ab282456e626abddbe8df2bbf')
FIXTURES = {
    'manifest.json': (1138, '412e64fd6b71437bb7fbcd1205b88e5b648881b427cc0bf5e7ebb59c952f430d'),
    'inputs.npz': (1252, 'd292c85633b69cad6bde9135f4ad0cd8f391fe95896adba9fc10b16fca11d38a'),
    'initialization.npz': (6549196, 'a5dcd623cff8c0e24969ea3aac0018ee5eb82a41ce7d8e3ad39f377c5d72da8b'),
}
PRODUCERS = {
    'control': (V2+'/control.py', 12421, '0e6f1dc2579953200d6d3786215b8f554e5670d703af260aa22c0fb347fcb6c0'),
    'ack': (V2+'/acknowledge.py', 5376, '2ae0ce36aeba73a26b9c21173343b39e7c55da9a5782ebfdefff4c3f9268ffc2'),
    'remote_compile': (V2+'/remote_compile.py', 7148, 'c23a577ad702e1fe783ac156cb1a1d9f2fa46842308d60a994aa384161844386'),
    'bootstrap': (V2+'/bootstrap.py', 8445, '3f8bcc8b9627eab2575bad711a46e8b6e7c649bee59d3dfbb6bd4cfad417d246'),
    'derive': (I+'/derive.py', 10341, '8a9b8d44906985a7816783d682d91fea84099e5418a88c6ecf24a08129015aae'),
    'prepare_inputs': (I+'/prepare_inputs.py', 4078, 'ab5460fcacff2dd82b9faf49d90cf5a68b810d67fc507c596cedd5c43f281caa'),
    'prepare_runtime': (I+'/prepare_runtime.py', 8951, 'a7d1e076c2f45a582968fe254ca71018a1fd1506ba88cf9cbfc9e1107b213ace'),
    'static_checker': ('continuation_research_20260926/resident_compile_static_audit_v1/audit.py', 13459, '201cb956d6a40ed8c325d22fdb0f445846322b444e6fd5356f17c933d1f0663b'),
    'initializer_checker': ('continuation_research_20260926/operator_source_v1/elf_audit_v1/audit.py', 8315, '44dd2082f4fea8ddc1fa91677bf5d6c14c6a61218f6921a97021ec3d455e71c8'),
    'elf_parser': ('continuation_research_20260923/row_owned_1d_baseline_v1/concurrent_halo_initializer_replay_v1/elf_metadata.py', 8837, '6469be27235e969c7ee21443a29dcc7d7c7d7d2ceaec4bea5a7c10f675dcc26d'),
    'memory_checker': ('continuation_research_20260923/compensated_arithmetic_probe_v1/attempt-v1/retrieved/elf_gate.py', 15129, '49df3b3eaf1e47b7933bd6ad32165ce3614421e932f6b7c0f27b308e6accfa21'),
    'contract': (P+'/contract.py', 6358, 'f5aba2116596a62ee894c361046ca4ecfd91ea0dbac358a503d1d99c85ce38b6'),
    'driver': (P+'/driver.py', 7718, 'a9815d1d09a761d5224d9b60f1e805085d20b55cb757d43cf61f11de9e61c67a'),
    'endpoint': (I+'/endpoint_audit.py', 11933, '4c4f9973723de37364b630cfbc4f2277c0ee2ee5d549ecae75bdc93d702c9e13'),
    'raw_auditor': (I+'/raw_audit.py', 4550, '254f3eb2bb497b8d3ef2c907241f32e8e7af6471ee575e2f55d2b762d6234e76'),
}
EVIDENCE_NAMES = set('''compile-receipt.json compile-preparation.json compile-retrieval.json
ack-result.json ack-intent.json ack-remote-source.py ack-stdout.txt ack-stderr.txt ack-transport-result.json
static-audit.json static-csr-replay.json static-memory-replay.json static-load-headroom-replay.json
compile-operation.json compile-process.json rpc-export-proof.json actual-rpc.json'''.split())


def need(value, label):
    if not value: raise ValueError(label)


def pin(pair):
    size, sha = pair
    need(type(size) is int and 0 <= size <= 256*1024**2 and
         type(sha) is str and re.fullmatch('[0-9a-f]{64}', sha), 'Typed bounded identity')
    return dict(bytes=size, sha256=sha)


def identity(raw):
    need(type(raw) is bytes and len(raw) <= 256*1024**2, 'Bounded bytes only')
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def safe(name):
    need(type(name) is str and 0 < len(name) <= 1024, 'Bounded relative path')
    path = PurePosixPath(name)
    need(path.as_posix() == name and not path.is_absolute() and 0 < len(path.parts) <= 64
         and all(part not in ('.', '..') and re.fullmatch(r'[A-Za-z0-9_.-]+', part)
                 and not part.endswith('.') and not re.fullmatch(r'(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])',
                 part.split('.')[0], re.I) for part in path.parts), 'Canonical path')
    return name


def _inventory(values, count):
    need(type(values) is dict and len(values) == count, 'Closed inventory count')
    need(len({safe(name).casefold() for name in values}) == count, 'No alias collision')
    for value in values.values():
        need(type(value) is dict and set(value) == {'bytes','sha256'}, 'Closed identity')
        need(value == pin((value['bytes'], value['sha256'])), 'Typed identity')


def _admission(raw):
    need(identity(raw) == pin(ADMISSION_PIN), 'Exact independently preserved admission')
    def pairs(items):
        out = {}
        for key, value in items:
            need(key not in out, 'Duplicate document key'); out[key] = value
        return out
    def bad(value): raise ValueError('Nonfinite JSON '+value)
    a = json.loads(raw, object_pairs_hook=pairs, parse_constant=bad)
    need(a['schema'] == 'geometric-resident-qeq-compile-admission-v1' and
         a['status'] == 'PASS_ACTUAL_COMPILE_ADMISSION' and a['arm'] == 'dense'
         and type(a['ABI']) is int and a['ABI'] == 27, 'Exact ABI27 dense admission')
    need(a['source_manifest_sha256'] == SOURCE_PIN[1] and a['assembler'] == pin(ASSEMBLER_PIN), 'Fixed source/producer join')
    expected = {name: pin(row[1:]) for name, row in PRODUCERS.items()}
    need(a['producer_identities'] == expected, 'All fifteen exact admitted producers')
    need(a['runtime_admitted'] is False and a['numerical_acceptance'] is False
         and a['future_runtime_authorization_required'] is True, 'Compile provenance is not runtime authority')
    for key, count in (('source_inventory',1004), ('build_inventory',1018), ('evidence_files',17)):
        _inventory(a[key], count)
    need(set(a['evidence_files']) == EVIDENCE_NAMES, 'Exact seventeen evidence names')
    return a


def build_plan(admission_raw):
    """Return pure mappings and trust bytes; never read/write or execute a tool.

    Root must freeze the returned trust SHA independently and bind it to a
    separately reviewed user-authorized operation record before preparation.
    """
    a = _admission(admission_raw)
    mapping, expected = {}, {}
    for alias_prefix, origin, inventory in (
        ('source/', R+'/source/', a['source_inventory']),
        ('build/', R+'/build/', a['build_inventory']),
        ('admission/', A+'/', a['evidence_files'])):
        for name, value in inventory.items():
            mapping[alias_prefix+name] = origin+name
            expected[alias_prefix+name] = dict(value)
    extras = {
        'admission/admission.json': (ADMISSION_PATH, ADMISSION_PIN),
        'candidate-manifest.json': (I+'/candidate-v2/dense/manifest.json', SOURCE_PIN),
        'portable/FREEZE.json': (P+'/FREEZE.json', FREEZE_PIN),
        'portable/driver.py': (P+'/driver.py', PRODUCERS['driver'][1:]),
        'portable/contract.py': (P+'/contract.py', PRODUCERS['contract'][1:]),
    }
    extras.update({'fixture/'+name: (P+'/fixture/'+name, value) for name, value in FIXTURES.items()})
    need(len(extras) == 8 and not set(extras) & set(mapping), 'Eight nonoverlapping extras')
    for alias, (origin, value) in extras.items():
        mapping[alias] = origin; expected[alias] = pin(value)
    need(len(mapping) == 2047 and len(set(mapping.values())) == 2047, 'Closed one-to-one scientific mapping')
    scientific_pairs = tuple((safe(alias), safe(mapping[alias])) for alias in sorted(mapping))
    producer_paths = {name: row[0] for name, row in PRODUCERS.items()}
    producer_paths.update(assembler=ASSEMBLER_PATH, portable_freeze=P+'/FREEZE.json')
    producer_pairs = tuple((safe(name), safe(producer_paths[name])) for name in sorted(producer_paths))
    need(len(producer_pairs) == len(set(producer_paths.values())) == 17, 'Exact distinct producer mapping')
    trust = dict(schema='dense-abi27-provenance-binding-v1', ABI=27, arm='dense',
        admission=pin(ADMISSION_PIN), assembler=pin(ASSEMBLER_PIN), source_manifest=pin(SOURCE_PIN),
        portable_freeze=pin(FREEZE_PIN),
        producer_identities={name: pin(row[1:]) for name, row in PRODUCERS.items()})
    trust_raw = json.dumps(trust, indent=2, sort_keys=True, allow_nan=False).encode('utf-8')
    return dict(scientific_pairs=scientific_pairs, producer_pairs=producer_pairs,
        expected_scientific=expected, trust_raw=trust_raw, trust_sha256=identity(trust_raw)['sha256'],
        adapter_path=ADAPTER_PATH, adapter_pin=pin(ADAPTER_PIN),
        contract_path=CONTRACT_PATH, contract_pin=pin(CONTRACT_PIN), reader_path=READER_PATH, reader_pin=pin(READER_PIN))
