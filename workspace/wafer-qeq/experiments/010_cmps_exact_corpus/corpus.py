'''Deterministic K1 differential corpus generator and verifier.

CMPS here denotes the abstract compiler problem jointly covering multicast
routing, packing, slot resources, and causal epoch scheduling.  Every
ordinary case is completed by exhaustive oracle search.  Every feasible case
is then solved independently with the fixed-tree MILP using the oracle trees.
Intentional search-cap cases are recorded without an optimality or
infeasibility claim.
'''

from __future__ import annotations

from collections import Counter
from dataclasses import asdict, dataclass, fields
import hashlib
import json
from pathlib import Path
import platform
import random
import sys
import time
from typing import Any

from waferqeq_compiler.bounds import compute_lower_bounds
from waferqeq_compiler.exact_fixed_tree import (
    fixed_tree_milp_certificate_record,
    fixed_tree_milp_certificate_sha256,
    fixed_tree_sha256,
    solve_fixed_tree_milp,
)
from waferqeq_compiler.ir import (
    AbstractProfile,
    MeshSpec,
    ValueDemand,
    WorkloadIR,
    abstract_profile_record,
    abstract_profile_sha256,
    schedule_record,
    schedule_sha256,
    workload_record,
    workload_sha256,
)
from waferqeq_compiler.oracle import (
    OracleSearchLimit,
    oracle_result_record,
    oracle_result_sha256,
    synthesize_exact_schedule,
)
from waferqeq_compiler.precedence import (
    build_fixed_batch_precedence_certificate,
    fixed_batch_precedence_certificate_record,
    fixed_batch_precedence_certificate_sha256,
    verify_fixed_batch_precedence_certificate,
)
from waferqeq_compiler.search_audit import fixed_tree_set_sha256
from waferqeq_compiler.verify import verify_schedule


CORPUS_ID = 'waferqeq-cmps-k1-v2'
CASE_SCHEMA = 'waferqeq.cmps-k1-differential-case'
MANIFEST_SCHEMA = 'waferqeq.cmps-k1-manifest'
SUMMARY_SCHEMA = 'waferqeq.cmps-k1-summary'
CONTENT_SCHEMA = 'waferqeq.cmps-k1-content'
CORPUS_VERSION = 2

SUPERSEDED_V1 = {
    'corpus_id': 'waferqeq-cmps-k1-v1',
    'version': 1,
    'manifest_file_sha256': (
        '028839bfec0fc9968a8d679fd46e6e98c21439514c9afb5b6604f9b55078103d'
    ),
    'content_sha256': (
        '8cd4db24886ef8a40463013d2ac61a621ec80409d08ea05a36b48139e9a66a88'
    ),
    'case_record_set_sha256': (
        '0419f1c2af0fabc1bbad195b294ae49267e9541658727bd277b26b229af3781b'
    ),
    'summary_file_sha256': (
        '0763af78f586e47466f768a2e8d1c39bfaa73ab090e49ee5c799ab4d656dbc3f'
    ),
}

CANONICAL_PORTABILITY = {
    'exact_runtime_identity_in_canonical_output': False,
    'repo_relative_source_paths': True,
    'numerical_certificate_solver_identity_retained': True,
    'runtime_diagnostic_is_noncanonical': True,
}
HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
CASES_DIR = HERE / 'cases'
MANIFEST_PATH = HERE / 'manifest.json'
SUMMARY_PATH = HERE / 'summary.json'
IMPLEMENTATION_SOURCE_PATHS = (
    'experiments/010_cmps_exact_corpus/corpus.py',
    'experiments/010_cmps_exact_corpus/run_corpus.py',
    'src/waferqeq_compiler/bounds.py',
    'src/waferqeq_compiler/codec.py',
    'src/waferqeq_compiler/exact_fixed_tree.py',
    'src/waferqeq_compiler/ir.py',
    'src/waferqeq_compiler/oracle.py',
    'src/waferqeq_compiler/precedence.py',
    'src/waferqeq_compiler/search_audit.py',
    'src/waferqeq_compiler/verify.py',
)


class CorpusMismatch(AssertionError):
    '''Raised when differential evidence or frozen bytes disagree.'''


def canonical_bytes(record: Any) -> bytes:
    return json.dumps(
        record,
        sort_keys=True,
        separators=(',', ':'),
        ensure_ascii=True,
        allow_nan=False,
    ).encode('ascii')


def record_sha256(record: Any) -> str:
    return hashlib.sha256(canonical_bytes(record)).hexdigest()


def file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def implementation_source_records() -> list[dict[str, str]]:
    records: list[dict[str, str]] = []
    for relative_path in IMPLEMENTATION_SOURCE_PATHS:
        path = REPO / relative_path
        if not path.is_file():
            raise CorpusMismatch(
                f'implementation source is absent: {relative_path}'
            )
        records.append(
            {
                'path': relative_path,
                'sha256': file_sha256(path),
            }
        )
    return records


def runtime_diagnostic_record() -> dict[str, object]:
    '''Return noncanonical diagnostics for the current replay process.'''

    return {
        'python_implementation': platform.python_implementation(),
        'python_version': platform.python_version(),
        'python_hexversion': sys.hexversion,
        'python_compiler': platform.python_compiler(),
        'python_build': list(platform.python_build()),
        'sys_platform': sys.platform,
        'platform_system': platform.system(),
        'platform_release': platform.release(),
        'platform_version': platform.version(),
        'platform_machine': platform.machine(),
    }


def verify_manifest_provenance(manifest: dict[str, Any]) -> None:
    if (
        manifest.get('schema') != MANIFEST_SCHEMA
        or manifest.get('version') != CORPUS_VERSION
        or manifest.get('corpus_id') != CORPUS_ID
    ):
        raise CorpusMismatch('manifest schema, version, or corpus ID differs')
    if manifest.get('supersession') != SUPERSEDED_V1:
        raise CorpusMismatch('manifest v1 supersession binding differs')
    if manifest.get('canonical_portability') != CANONICAL_PORTABILITY:
        raise CorpusMismatch('manifest canonical portability contract differs')
    if 'runtime_environment' in manifest:
        raise CorpusMismatch('manifest embeds nonportable runtime identity')
    if manifest.get('implementation_sources') != (
        implementation_source_records()
    ):
        raise CorpusMismatch(
            'manifest implementation source digests differ from worktree'
        )


@dataclass(frozen=True, slots=True)
class CaseSpec:
    case_id: str
    family: str
    seed: int
    tags: tuple[str, ...]
    workload: WorkloadIR
    profile: AbstractProfile
    max_states: int = 50_000
    max_epoch_actions: int = 300_000
    expected_execution: str = 'complete'

    def __post_init__(self) -> None:
        if not self.case_id or not self.case_id.isascii():
            raise ValueError('case_id must be nonempty ASCII')
        if self.family not in {'adversarial', 'random', 'cap'}:
            raise ValueError('unsupported corpus case family')
        if self.tags != tuple(sorted(set(self.tags))):
            raise ValueError('case tags must be sorted and unique')
        if self.expected_execution not in {'complete', 'capped'}:
            raise ValueError('unsupported expected execution class')
        if self.max_states <= 0 or self.max_epoch_actions <= 0:
            raise ValueError('case search caps must be positive')


@dataclass(frozen=True, slots=True)
class CorpusRunReport:
    corpus_id: str
    manifest_file_sha256: str
    content_sha256: str
    case_count: int
    completed_count: int
    optimal_count: int
    infeasible_count: int
    capped_count: int
    differential_checked_count: int
    mismatch_count: int
    elapsed_seconds: float
    reran_solvers: bool
    runtime_diagnostic: dict[str, object]


def _resources(
    send: int,
    receive: int,
    *,
    split_names: bool = False,
) -> tuple[tuple[str, int], ...]:
    result: list[tuple[str, int]] = []
    if split_names:
        result.extend((f'sender:send{i}', 1) for i in range(send))
        result.extend((f'receiver:recv{i}', 1) for i in range(receive))
    else:
        if send:
            result.append(('sender:send0', send))
        if receive:
            result.append(('receiver:recv0', receive))
    return tuple(sorted(result))


def _profile(
    case_id: str,
    *,
    slots: int = 1,
    batch_words: int = 1,
    outgoing: int = 1,
    incoming: int = 1,
    resident_words: int = 8,
    send_resources: int = 1,
    receive_resources: int = 1,
    split_names: bool = False,
) -> AbstractProfile:
    capacities = _resources(
        send_resources,
        receive_resources,
        split_names=split_names,
    )
    if not capacities:
        capacities = (('unrelated:resource0', 1),)
    return AbstractProfile(
        profile_id=f'{CORPUS_ID}:{case_id}',
        slots_per_epoch=slots,
        max_batch_words=batch_words,
        max_outgoing_batches_per_pe_slot=outgoing,
        max_incoming_batches_per_pe_slot=incoming,
        max_resident_words_per_pe=resident_words,
        resource_capacities=capacities,
    )


def _workload(
    case_id: str,
    width: int,
    height: int,
    demands: tuple[ValueDemand, ...],
) -> WorkloadIR:
    return WorkloadIR(
        mesh=MeshSpec(width, height),
        demands=demands,
        label=f'{CORPUS_ID}:{case_id}',
        provenance=(('corpus_case_id', case_id),),
    )


def _case(
    case_id: str,
    *,
    family: str,
    seed: int,
    tags: tuple[str, ...],
    workload: WorkloadIR,
    profile: AbstractProfile,
    max_states: int = 50_000,
    max_epoch_actions: int = 300_000,
    expected_execution: str = 'complete',
) -> CaseSpec:
    return CaseSpec(
        case_id=case_id,
        family=family,
        seed=seed,
        tags=tuple(sorted(tags)),
        workload=workload,
        profile=profile,
        max_states=max_states,
        max_epoch_actions=max_epoch_actions,
        expected_execution=expected_execution,
    )


def _adversarial_cases() -> list[CaseSpec]:
    cases: list[CaseSpec] = []

    def add(
        suffix: str,
        width: int,
        height: int,
        demands: tuple[ValueDemand, ...],
        tags: tuple[str, ...],
        **profile_kwargs: Any,
    ) -> None:
        case_id = f'a{len(cases):02d}-{suffix}'
        workload = _workload(case_id, width, height, demands)
        cases.append(
            _case(
                case_id,
                family='adversarial',
                seed=1_000 + len(cases),
                tags=tags,
                workload=workload,
                profile=_profile(case_id, **profile_kwargs),
            )
        )

    add(
        'local-zero',
        1,
        1,
        (ValueDemand(0, 0, (0,), 3),),
        ('local', 'zero-epoch'),
        batch_words=1,
        resident_words=3,
    )
    add(
        'one-hop',
        2,
        1,
        (ValueDemand(0, 0, (0, 1), 1),),
        ('topology', 'unicast'),
    )
    add(
        'two-hop-two-slots',
        3,
        1,
        (ValueDemand(0, 0, (0, 2), 1),),
        ('causality', 'slots', 'topology'),
        slots=2,
    )
    add(
        'four-pe-branch',
        2,
        2,
        (ValueDemand(0, 0, (0, 1, 2, 3), 1),),
        ('fanout', 'multicast', 'topology'),
        outgoing=2,
        send_resources=2,
        split_names=True,
    )
    add(
        'center-fanout-two-resources',
        3,
        1,
        (ValueDemand(0, 1, (0, 1, 2), 1),),
        ('fanout', 'named-resources'),
        outgoing=2,
        send_resources=2,
        split_names=True,
    )
    add(
        'center-fanout-one-resource',
        3,
        1,
        (ValueDemand(0, 1, (0, 1, 2), 1),),
        ('fanout', 'resource-bottleneck'),
        outgoing=2,
        send_resources=1,
    )
    add(
        'opposite-directed-links',
        2,
        1,
        (
            ValueDemand(0, 0, (0, 1), 1),
            ValueDemand(1, 1, (0, 1), 1),
        ),
        ('directed-links', 'opposite-traffic'),
        resident_words=2,
    )
    add(
        'exact-pack',
        2,
        1,
        (
            ValueDemand(0, 0, (0, 1), 2),
            ValueDemand(1, 0, (0, 1), 1),
        ),
        ('packing', 'word-capacity'),
        batch_words=3,
        resident_words=3,
    )
    add(
        'nonpackable-pipeline',
        3,
        1,
        (
            ValueDemand(0, 0, (0, 2), 2),
            ValueDemand(1, 0, (0, 2), 2),
        ),
        ('causality', 'packing', 'pipeline'),
        batch_words=3,
        resident_words=4,
    )
    add(
        'two-slot-two-batches',
        2,
        1,
        tuple(
            ValueDemand(value_id, 0, (0, 1), 1)
            for value_id in range(4)
        ),
        ('packing', 'slots'),
        slots=2,
        batch_words=2,
        resident_words=4,
    )
    add(
        'memory-forced-route',
        2,
        2,
        (
            ValueDemand(0, 0, (0, 3), 1),
            ValueDemand(1, 1, (1,), 1),
        ),
        ('memory', 'route-choice'),
        resident_words=1,
    )
    add(
        'memory-blocked-line',
        3,
        1,
        (
            ValueDemand(0, 0, (0, 2), 1),
            ValueDemand(1, 1, (1,), 1),
        ),
        ('infeasible', 'memory'),
        resident_words=1,
    )
    add(
        'oversized-remote',
        2,
        1,
        (ValueDemand(0, 0, (0, 1), 2),),
        ('infeasible', 'packing'),
        batch_words=1,
        resident_words=2,
    )
    add(
        'source-memory-overflow',
        2,
        1,
        (
            ValueDemand(0, 0, (0,), 1),
            ValueDemand(1, 0, (0,), 1),
        ),
        ('infeasible', 'memory', 'source'),
        resident_words=1,
    )
    add(
        'missing-sender-resource',
        2,
        1,
        (ValueDemand(0, 0, (0, 1), 1),),
        ('infeasible', 'named-resources'),
        send_resources=0,
        receive_resources=1,
    )
    add(
        'missing-receiver-resource',
        2,
        1,
        (ValueDemand(0, 0, (0, 1), 1),),
        ('infeasible', 'named-resources'),
        send_resources=1,
        receive_resources=0,
    )
    add(
        'asymmetric-bin-packing',
        2,
        1,
        (
            ValueDemand(0, 0, (0, 1), 3),
            ValueDemand(1, 0, (0, 1), 2),
            ValueDemand(2, 0, (0, 1), 1),
        ),
        ('asymmetric-payloads', 'packing'),
        batch_words=4,
        resident_words=6,
    )
    add(
        'receiver-bottleneck',
        3,
        1,
        (
            ValueDemand(0, 0, (0, 1), 1),
            ValueDemand(1, 2, (1, 2), 1),
        ),
        ('incoming-capacity', 'resource-bottleneck'),
        incoming=1,
        receive_resources=1,
        resident_words=2,
    )
    add(
        'receiver-parallel',
        3,
        1,
        (
            ValueDemand(0, 0, (0, 1), 1),
            ValueDemand(1, 2, (1, 2), 1),
        ),
        ('incoming-capacity', 'named-resources'),
        incoming=2,
        receive_resources=2,
        split_names=True,
        resident_words=2,
    )
    add(
        'independent-parallel-hops',
        2,
        2,
        (
            ValueDemand(0, 0, (0, 1), 1),
            ValueDemand(1, 2, (2, 3), 1),
        ),
        ('parallelism', 'topology'),
    )
    add(
        'shared-prefix-multicast',
        3,
        1,
        (ValueDemand(0, 0, (0, 1, 2), 1),),
        ('multicast', 'shared-prefix'),
    )
    add(
        'three-hop-many-slots',
        4,
        1,
        (ValueDemand(0, 0, (0, 3), 1),),
        ('causality', 'slots', 'topology'),
        slots=2,
    )
    add(
        'headline-exceeds-named-capacity',
        2,
        2,
        (ValueDemand(0, 0, (0, 1, 2), 1),),
        ('fanout', 'resource-bottleneck'),
        outgoing=2,
        send_resources=1,
    )
    add(
        'two-values-two-sources',
        2,
        2,
        (
            ValueDemand(0, 0, (0, 3), 1),
            ValueDemand(1, 3, (0, 3), 1),
        ),
        ('opposite-traffic', 'route-choice'),
        resident_words=2,
    )
    add(
        'batch-boundary-exact',
        3,
        1,
        (
            ValueDemand(0, 1, (0, 1), 2),
            ValueDemand(1, 1, (1, 2), 2),
        ),
        ('fanout', 'packing', 'word-capacity'),
        batch_words=2,
        outgoing=2,
        send_resources=2,
        split_names=True,
        resident_words=4,
    )
    return cases


def _random_resource_capacities(
    rng: random.Random,
    send: int,
    receive: int,
) -> tuple[tuple[str, int], ...]:
    return _resources(
        send,
        receive,
        split_names=bool(rng.getrandbits(1)),
    )


def _random_cases(count: int = 36) -> list[CaseSpec]:
    result: list[CaseSpec] = []
    meshes = ((2, 1), (3, 1), (2, 2))
    for index in range(count):
        seed = 20_000 + index
        rng = random.Random(seed)
        width, height = meshes[index % len(meshes)]
        pe_count = width * height
        value_count = 1 + rng.randrange(3)
        demands: list[ValueDemand] = []
        for value_id in range(value_count):
            source = rng.randrange(pe_count)
            terminals = {source}
            for pe in range(pe_count):
                if pe != source and rng.random() < 0.42:
                    terminals.add(pe)
            if len(terminals) == 1 and rng.random() < 0.8:
                terminals.add((source + 1 + rng.randrange(pe_count - 1)) % pe_count)
            demands.append(
                ValueDemand(
                    value_id,
                    source,
                    tuple(sorted(terminals)),
                    1 + rng.randrange(3),
                )
            )

        case_id = f'r{index:02d}-seed-{seed}'
        workload = _workload(
            case_id,
            width,
            height,
            tuple(demands),
        )
        mandatory_words = [0] * pe_count
        for demand in demands:
            for terminal in demand.terminal_pes:
                mandatory_words[terminal] += demand.payload_words
        mandatory_max = max(mandatory_words)
        if index % 11 == 0 and mandatory_max > 1:
            resident_words = mandatory_max - 1
        else:
            resident_words = mandatory_max + rng.randrange(3)
        batch_words = (
            max(demand.payload_words for demand in demands)
            if index % 5
            else 1 + rng.randrange(3)
        )
        slots = 1 + rng.randrange(2)
        outgoing = 1 + rng.randrange(2)
        incoming = 1 + rng.randrange(2)
        send_resources = 1 + rng.randrange(2)
        receive_resources = 1 + rng.randrange(2)
        capacities = _random_resource_capacities(
            rng, send_resources, receive_resources
        )
        profile = AbstractProfile(
            profile_id=f'{CORPUS_ID}:{case_id}',
            slots_per_epoch=slots,
            max_batch_words=batch_words,
            max_outgoing_batches_per_pe_slot=outgoing,
            max_incoming_batches_per_pe_slot=incoming,
            max_resident_words_per_pe=max(1, resident_words),
            resource_capacities=capacities,
        )
        result.append(
            _case(
                case_id,
                family='random',
                seed=seed,
                tags=(
                    'explicit-seed',
                    'random',
                    f'mesh-{width}x{height}',
                    f'values-{value_count}',
                ),
                workload=workload,
                profile=profile,
            )
        )
    return result


def _cap_cases() -> list[CaseSpec]:
    result: list[CaseSpec] = []

    def add(
        suffix: str,
        demands: tuple[ValueDemand, ...],
        *,
        max_states: int,
        max_epoch_actions: int,
        slots: int = 1,
    ) -> None:
        case_id = f'c{len(result):02d}-{suffix}'
        workload = _workload(case_id, 2, 2, demands)
        result.append(
            _case(
                case_id,
                family='cap',
                seed=30_000 + len(result),
                tags=('cap-abort', 'no-completion-claim'),
                workload=workload,
                profile=_profile(
                    case_id,
                    slots=slots,
                    batch_words=2,
                    outgoing=2,
                    incoming=2,
                    resident_words=6,
                    send_resources=2,
                    receive_resources=2,
                ),
                max_states=max_states,
                max_epoch_actions=max_epoch_actions,
                expected_execution='capped',
            )
        )

    add(
        'state-one',
        (ValueDemand(0, 0, (0, 1, 2, 3), 1),),
        max_states=1,
        max_epoch_actions=100_000,
    )
    add(
        'action-one',
        (
            ValueDemand(0, 0, (0, 3), 1),
            ValueDemand(1, 0, (0, 3), 1),
        ),
        max_states=50_000,
        max_epoch_actions=1,
    )
    add(
        'state-two-multivalue',
        (
            ValueDemand(0, 0, (0, 3), 1),
            ValueDemand(1, 1, (1, 2), 1),
            ValueDemand(2, 2, (1, 2), 1),
        ),
        max_states=2,
        max_epoch_actions=100_000,
    )
    add(
        'action-two-two-slots',
        (
            ValueDemand(0, 0, (0, 1, 2, 3), 1),
            ValueDemand(1, 3, (0, 1, 2, 3), 1),
        ),
        max_states=50_000,
        max_epoch_actions=2,
        slots=2,
    )
    return result


def generate_case_specs() -> tuple[CaseSpec, ...]:
    cases = (*_adversarial_cases(), *_random_cases(), *_cap_cases())
    identifiers = tuple(case.case_id for case in cases)
    if len(identifiers) != len(set(identifiers)):
        raise CorpusMismatch('generated case IDs are not unique')
    if identifiers != tuple(sorted(identifiers)):
        cases = tuple(sorted(cases, key=lambda case: case.case_id))
    return tuple(cases)


def case_input_record(case: CaseSpec) -> dict[str, Any]:
    return {
        'case_id': case.case_id,
        'family': case.family,
        'seed': case.seed,
        'tags': list(case.tags),
        'workload': workload_record(case.workload),
        'workload_sha256': workload_sha256(case.workload),
        'abstract_profile': abstract_profile_record(case.profile),
        'abstract_profile_sha256': abstract_profile_sha256(case.profile),
        'oracle_caps': {
            'max_states': case.max_states,
            'max_epoch_actions': case.max_epoch_actions,
        },
        'expected_execution': case.expected_execution,
    }


def _epoch_lower_bounds(report: object) -> dict[str, int]:
    selected: dict[str, int] = {}
    for field in fields(report):
        name = field.name
        value = getattr(report, name)
        if value is None:
            continue
        if (
            name.endswith('_epoch_bound')
            or name == 'minimum_abstract_profile_epochs'
            or name in {
                'shortest_path_dilation_hops',
                'fixed_tree_dilation_hops',
            }
        ):
            if not isinstance(value, int):
                raise CorpusMismatch(f'bound {name} is not an integer')
            selected[name] = value
    return dict(sorted(selected.items()))


def _certificate_evidence(schedule: object) -> dict[str, Any]:
    certificate = build_fixed_batch_precedence_certificate(schedule)
    replay = verify_fixed_batch_precedence_certificate(
        schedule, certificate
    )
    return {
        'certificate': fixed_batch_precedence_certificate_record(
            certificate
        ),
        'certificate_sha256': (
            fixed_batch_precedence_certificate_sha256(certificate)
        ),
        'replay': asdict(replay),
    }


def _optimal_outcome(case: CaseSpec, oracle: object) -> dict[str, Any]:
    schedule = oracle.schedule
    optimum = oracle.optimal_epoch_count
    if schedule is None or optimum is None:
        raise CorpusMismatch('optimal oracle result is incomplete')
    verification = verify_schedule(schedule, profile=case.profile)
    if verification.epoch_count != optimum:
        raise CorpusMismatch('oracle objective differs from verifier replay')

    bounds = compute_lower_bounds(
        case.workload,
        schedule=schedule,
        profile=case.profile,
    )
    expected_workload_sha256 = workload_sha256(case.workload)
    expected_profile_sha256 = abstract_profile_sha256(case.profile)
    expected_tree_set_sha256 = fixed_tree_set_sha256(
        case.workload,
        schedule.trees,
    )
    expected_schedule_sha256 = schedule_sha256(schedule)
    if bounds.workload_sha256 != expected_workload_sha256:
        raise CorpusMismatch('lower bounds bind a different workload')
    if bounds.abstract_profile_sha256 != expected_profile_sha256:
        raise CorpusMismatch('lower bounds bind a different profile')
    if bounds.fixed_tree_set_sha256 != expected_tree_set_sha256:
        raise CorpusMismatch('lower bounds bind different fixed trees')
    if bounds.schedule_sha256 != expected_schedule_sha256:
        raise CorpusMismatch('lower bounds bind a different schedule')
    checked_bounds = _epoch_lower_bounds(bounds)
    violations = {
        name: value
        for name, value in checked_bounds.items()
        if value > optimum
    }
    if violations:
        raise CorpusMismatch(
            f'lower bound exceeds exact optimum in {case.case_id}: '
            f'{violations}'
        )
    if bounds.schedule_epoch_count != optimum:
        raise CorpusMismatch('bound evaluator schedule count differs')

    fixed = solve_fixed_tree_milp(
        case.workload,
        schedule.trees,
        case.profile,
        incumbent=schedule,
    )
    fixed_verification = verify_schedule(
        fixed.schedule, profile=case.profile
    )
    if fixed.verification != fixed_verification:
        raise CorpusMismatch('fixed-tree verifier replay differs')
    if fixed_verification.epoch_count != optimum:
        raise CorpusMismatch(
            f'fixed-tree MILP disagrees with oracle in {case.case_id}: '
            f'{fixed_verification.epoch_count} != {optimum}'
        )
    certificate = fixed.certificate
    if not certificate.integer_rows_replayed:
        raise CorpusMismatch('MILP integer rows were not replayed')
    if not certificate.verifier_replayed:
        raise CorpusMismatch('MILP verifier was not replayed')
    if certificate.optimal_epoch_count != optimum:
        raise CorpusMismatch('MILP certificate objective differs')
    if certificate.mip_gap_hex != float(0.0).hex():
        raise CorpusMismatch('MILP certificate has a nonzero gap')

    oracle_precedence = _certificate_evidence(schedule)
    fixed_precedence = _certificate_evidence(fixed.schedule)
    for evidence in (oracle_precedence, fixed_precedence):
        if evidence['replay']['minimum_causal_epochs'] > optimum:
            raise CorpusMismatch(
                'fixed-batch precedence exceeds exact schedule epochs'
            )

    return {
        'classification': 'optimal',
        'claims': {
            'fixed_placement_global_abstract_optimum': True,
            'fixed_tree_milp_optimum_on_oracle_trees': True,
            'csl_image_legality': False,
            'physical_cycles': False,
            'physical_wse_performance': False,
        },
        'optimal_epoch_count': optimum,
        'oracle': {
            'result': oracle_result_record(oracle),
            'result_sha256': oracle_result_sha256(oracle),
            'schedule': schedule_record(schedule),
            'schedule_sha256': schedule_sha256(schedule),
            'verification': asdict(verification),
        },
        'fixed_tree_milp': {
            'trees_sha256': fixed_tree_sha256(
                case.workload, schedule.trees
            ),
            'certificate': fixed_tree_milp_certificate_record(certificate),
            'certificate_sha256': (
                fixed_tree_milp_certificate_sha256(certificate)
            ),
            'schedule': schedule_record(fixed.schedule),
            'schedule_sha256': schedule_sha256(fixed.schedule),
            'verification': asdict(fixed_verification),
        },
        'differential': {
            'exact_epoch_agreement': True,
            'oracle_epoch_count': optimum,
            'fixed_tree_milp_epoch_count': (
                fixed_verification.epoch_count
            ),
        },
        'lower_bounds': {
            'checked_epoch_bounds': checked_bounds,
            'all_checked_bounds_leq_exact_optimum': True,
            'report': asdict(bounds),
        },
        'fixed_batch_precedence': {
            'oracle_schedule': oracle_precedence,
            'milp_schedule': fixed_precedence,
        },
    }


def evaluate_case(case: CaseSpec) -> dict[str, Any]:
    input_record = case_input_record(case)
    try:
        oracle = synthesize_exact_schedule(
            case.workload,
            profile=case.profile,
            max_states=case.max_states,
            max_epoch_actions=case.max_epoch_actions,
        )
    except OracleSearchLimit as error:
        if case.expected_execution != 'capped':
            raise CorpusMismatch(
                f'ordinary case unexpectedly hit a cap: {case.case_id}'
            ) from error
        outcome: dict[str, Any] = {
            'classification': 'capped',
            'exception_type': type(error).__name__,
            'message': str(error),
            'claims': {
                'optimality': False,
                'infeasibility': False,
                'csl_image_legality': False,
                'physical_cycles': False,
                'physical_wse_performance': False,
            },
            'not_run': {
                'fixed_tree_milp': 'no oracle incumbent after cap abort',
                'lower_bound_comparison': 'no finite exact optimum',
                'precedence_certificate': 'no completed schedule',
            },
        }
    else:
        if case.expected_execution == 'capped':
            raise CorpusMismatch(
                f'cap probe unexpectedly completed: {case.case_id}'
            )
        if oracle.status == 'optimal':
            outcome = _optimal_outcome(case, oracle)
        elif oracle.status == 'infeasible':
            outcome = {
                'classification': 'infeasible',
                'claims': {
                    'fixed_placement_abstract_infeasibility': True,
                    'optimality': False,
                    'csl_image_legality': False,
                    'physical_cycles': False,
                    'physical_wse_performance': False,
                },
                'oracle': {
                    'result': oracle_result_record(oracle),
                    'result_sha256': oracle_result_sha256(oracle),
                },
                'not_run': {
                    'fixed_tree_milp': (
                        'no feasible oracle schedule or fixed-tree incumbent'
                    ),
                    'lower_bound_comparison': 'no finite exact optimum',
                    'precedence_certificate': 'no completed schedule',
                },
            }
        else:
            raise CorpusMismatch(
                f'unknown oracle status in {case.case_id}: {oracle.status}'
            )

    return {
        'schema': CASE_SCHEMA,
        'version': CORPUS_VERSION,
        'corpus_id': CORPUS_ID,
        'case_id': case.case_id,
        'input_sha256': record_sha256(input_record),
        'input': input_record,
        'outcome': outcome,
    }


def _summary_record(
    entries: list[dict[str, Any]],
    records: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    classifications = Counter(
        record['outcome']['classification'] for record in records.values()
    )
    families = Counter(
        record['input']['family'] for record in records.values()
    )
    tags = Counter(
        tag
        for record in records.values()
        for tag in record['input']['tags']
    )
    completed = classifications['optimal'] + classifications['infeasible']
    return {
        'schema': SUMMARY_SCHEMA,
        'version': CORPUS_VERSION,
        'corpus_id': CORPUS_ID,
        'supersession': dict(SUPERSEDED_V1),
        'canonical_portability': dict(CANONICAL_PORTABILITY),
        'case_count': len(records),
        'completed_count': completed,
        'optimal_count': classifications['optimal'],
        'infeasible_count': classifications['infeasible'],
        'capped_count': classifications['capped'],
        'differential_checked_count': classifications['optimal'],
        'differential_mismatch_count': 0,
        'outcome_counts': dict(sorted(classifications.items())),
        'family_counts': dict(sorted(families.items())),
        'tag_counts': dict(sorted(tags.items())),
        'case_record_set_sha256': record_sha256(entries),
        'seed_set_sha256': record_sha256(
            [
                {
                    'case_id': record['case_id'],
                    'seed': record['input']['seed'],
                }
                for record in records.values()
            ]
        ),
        'claim_boundary': {
            'oracle_scope': (
                'fixed-placement-route-pack-slot-epoch-v1'
            ),
            'claims_apply_only_to_enumerated_cases': True,
            'cross_case_generalization_claimed': False,
            'fixed_tree_milp_is_formal_proof': False,
            'capped_cases_make_completion_claim': False,
            'lower_bound_reports_hash_bind_inputs': True,
            'canonical_bytes_bind_exact_runtime_identity': False,
            'numerical_certificate_solver_identity_retained': True,
            'csl_image_legality': False,
            'physical_cycles': False,
            'physical_wse_performance': False,
        },
    }


def _content_record(
    entries: list[dict[str, Any]],
    *,
    summary_sha256: str,
    implementation_sources: list[dict[str, str]],
) -> dict[str, Any]:
    return {
        'schema': CONTENT_SCHEMA,
        'version': CORPUS_VERSION,
        'corpus_id': CORPUS_ID,
        'supersession': dict(SUPERSEDED_V1),
        'canonical_portability': dict(CANONICAL_PORTABILITY),
        'entries': entries,
        'summary_sha256': summary_sha256,
        'implementation_sources': implementation_sources,
    }


def build_corpus() -> tuple[
    dict[str, dict[str, Any]],
    dict[str, Any],
    dict[str, Any],
]:
    records: dict[str, dict[str, Any]] = {}
    entries: list[dict[str, Any]] = []
    for case in generate_case_specs():
        record = evaluate_case(case)
        records[case.case_id] = record
        entries.append(
            {
                'case_id': case.case_id,
                'path': f'cases/{case.case_id}.json',
                'input_sha256': record['input_sha256'],
                'record_sha256': record_sha256(record),
                'classification': record['outcome']['classification'],
            }
        )
    summary = _summary_record(entries, records)
    generator_sha = file_sha256(Path(__file__))
    implementation_sources = implementation_source_records()
    summary_sha256 = record_sha256(summary)
    content_record = _content_record(
        entries,
        summary_sha256=summary_sha256,
        implementation_sources=implementation_sources,
    )
    manifest_without_self = {
        'schema': MANIFEST_SCHEMA,
        'version': CORPUS_VERSION,
        'corpus_id': CORPUS_ID,
        'supersession': dict(SUPERSEDED_V1),
        'canonical_portability': dict(CANONICAL_PORTABILITY),
        'generator_sha256': generator_sha,
        'implementation_sources': implementation_sources,
        'case_count': len(entries),
        'completed_count': summary['completed_count'],
        'entries': entries,
        'summary_path': 'summary.json',
        'summary_sha256': summary_sha256,
        'content_sha256': record_sha256(content_record),
    }
    manifest = dict(manifest_without_self)
    manifest['manifest_payload_sha256'] = record_sha256(
        manifest_without_self
    )
    return records, summary, manifest


def write_frozen_corpus() -> dict[str, Any]:
    records, summary, manifest = build_corpus()
    CASES_DIR.mkdir(parents=True, exist_ok=True)
    expected_names = {f'{case_id}.json' for case_id in records}
    observed_names = {
        path.name for path in CASES_DIR.glob('*.json')
    }
    stale = observed_names - expected_names
    if stale:
        raise CorpusMismatch(
            f'refusing to overwrite corpus with stale records: {sorted(stale)}'
        )
    for case_id, record in records.items():
        (CASES_DIR / f'{case_id}.json').write_bytes(
            canonical_bytes(record)
        )
    SUMMARY_PATH.write_bytes(canonical_bytes(summary))
    MANIFEST_PATH.write_bytes(canonical_bytes(manifest))
    return manifest


def _load_canonical_json(path: Path) -> dict[str, Any]:
    payload = path.read_bytes()
    record = json.loads(payload)
    if canonical_bytes(record) != payload:
        raise CorpusMismatch(f'frozen JSON is noncanonical: {path}')
    if not isinstance(record, dict):
        raise CorpusMismatch(f'frozen JSON root is not an object: {path}')
    return record


def verify_frozen_corpus(
    *,
    rerun_solvers: bool = True,
) -> CorpusRunReport:
    started = time.perf_counter()
    manifest = _load_canonical_json(MANIFEST_PATH)
    manifest_payload = dict(manifest)
    observed_self_digest = manifest_payload.pop(
        'manifest_payload_sha256', None
    )
    if observed_self_digest != record_sha256(manifest_payload):
        raise CorpusMismatch('manifest payload digest mismatch')
    verify_manifest_provenance(manifest)
    if manifest.get('generator_sha256') != file_sha256(Path(__file__)):
        raise CorpusMismatch('manifest generator digest differs from source')

    specs = generate_case_specs()
    spec_by_id = {case.case_id: case for case in specs}
    entries = manifest.get('entries')
    if not isinstance(entries, list):
        raise CorpusMismatch('manifest entries are absent')
    if manifest.get('case_count') != len(entries):
        raise CorpusMismatch('manifest case count differs from entries')
    if tuple(entry['case_id'] for entry in entries) != tuple(spec_by_id):
        raise CorpusMismatch('manifest case IDs differ from generator')

    frozen_records: dict[str, dict[str, Any]] = {}
    for entry in entries:
        case_id = entry['case_id']
        path = HERE / entry['path']
        record = _load_canonical_json(path)
        if (
            record.get('schema') != CASE_SCHEMA
            or record.get('version') != CORPUS_VERSION
            or record.get('corpus_id') != CORPUS_ID
            or record.get('case_id') != case_id
        ):
            raise CorpusMismatch(f'case identity differs: {case_id}')
        if file_sha256(path) != entry['record_sha256']:
            raise CorpusMismatch(f'case file digest mismatch: {case_id}')
        if record_sha256(record) != entry['record_sha256']:
            raise CorpusMismatch(f'case record digest mismatch: {case_id}')
        expected_input = case_input_record(spec_by_id[case_id])
        if record['input'] != expected_input:
            raise CorpusMismatch(f'case input differs from generator: {case_id}')
        if record['input_sha256'] != record_sha256(expected_input):
            raise CorpusMismatch(f'case input digest mismatch: {case_id}')
        frozen_records[case_id] = record

    summary = _load_canonical_json(SUMMARY_PATH)
    if (
        summary.get('schema') != SUMMARY_SCHEMA
        or summary.get('version') != CORPUS_VERSION
        or summary.get('corpus_id') != CORPUS_ID
    ):
        raise CorpusMismatch('summary schema, version, or corpus ID differs')
    if file_sha256(SUMMARY_PATH) != manifest['summary_sha256']:
        raise CorpusMismatch('summary file digest mismatch')
    expected_summary = _summary_record(entries, frozen_records)
    if summary != expected_summary:
        raise CorpusMismatch('frozen summary differs from case records')
    expected_content = record_sha256(
        _content_record(
            entries,
            summary_sha256=manifest['summary_sha256'],
            implementation_sources=manifest['implementation_sources'],
        )
    )
    if manifest['content_sha256'] != expected_content:
        raise CorpusMismatch('manifest content digest mismatch')

    if rerun_solvers:
        for case in specs:
            observed = evaluate_case(case)
            if canonical_bytes(observed) != canonical_bytes(
                frozen_records[case.case_id]
            ):
                raise CorpusMismatch(
                    f'differential replay differs: {case.case_id}'
                )

    elapsed = time.perf_counter() - started
    return CorpusRunReport(
        corpus_id=CORPUS_ID,
        manifest_file_sha256=file_sha256(MANIFEST_PATH),
        content_sha256=manifest['content_sha256'],
        case_count=summary['case_count'],
        completed_count=summary['completed_count'],
        optimal_count=summary['optimal_count'],
        infeasible_count=summary['infeasible_count'],
        capped_count=summary['capped_count'],
        differential_checked_count=summary[
            'differential_checked_count'
        ],
        mismatch_count=summary['differential_mismatch_count'],
        elapsed_seconds=elapsed,
        reran_solvers=rerun_solvers,
        runtime_diagnostic=runtime_diagnostic_record(),
    )
