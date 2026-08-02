'''Safe initial topology and abstract-profile lower bounds.'''

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass

from .ir import (
    AbstractProfile,
    MulticastTree,
    ScheduleIR,
    WorkloadIR,
    abstract_profile_sha256,
    schedule_sha256,
    workload_sha256,
)
from .search_audit import fixed_tree_set_sha256
from .verify import verify_multicast_trees, verify_schedule


def _ceil_div(numerator: int, denominator: int) -> int:
    if numerator < 0 or denominator <= 0:
        raise ValueError('exact ceiling division requires n >= 0 and d > 0')
    return (numerator + denominator - 1) // denominator


def _require_sha256(name: str, value: object) -> None:
    if (
        not isinstance(value, str)
        or len(value) != 64
        or any(character not in '0123456789abcdef' for character in value)
    ):
        raise ValueError(f'{name} must be a lowercase SHA-256 digest')


def _require_counter_witness(
    name: str,
    maximum: int | None,
    witness: object | None,
) -> None:
    if maximum is None:
        if witness is not None:
            raise ValueError(f'{name} witness exists without a bound metric')
        return
    if (
        not isinstance(maximum, int)
        or isinstance(maximum, bool)
        or maximum < 0
    ):
        raise ValueError(f'{name} maximum must be a nonnegative integer')
    if (maximum > 0) != (witness is not None):
        raise ValueError(
            f'{name} witness must be present exactly when its maximum is positive'
        )


@dataclass(frozen=True, slots=True)
class AxisCutBound:
    axis: str
    cut_index: int
    direction: str
    mandatory_words: int
    parallel_directed_links: int
    average_words_per_link_ceiling: int


CutBound = AxisCutBound


@dataclass(frozen=True, slots=True)
class SingletonCutBound:
    pe: int
    mandatory_remote_values: int
    mandatory_incoming_words: int
    incoming_directed_links: int
    average_words_per_link_ceiling: int
    indivisible_words_per_link_lower_bound: int


@dataclass(frozen=True, slots=True)
class LowerBoundReport:
    workload_sha256: str
    fixed_tree_set_sha256: str | None
    abstract_profile_id: str | None
    abstract_profile_sha256: str | None
    schedule_sha256: str | None
    shortest_path_dilation_hops: int
    maximum_source_injection_words: int
    maximum_receiver_acceptance_words: int
    maximum_axis_cut_average_words_per_link: int
    axis_cuts: tuple[AxisCutBound, ...]
    maximum_singleton_cut_average_words_per_link: int
    maximum_singleton_cut_indivisible_words_per_link: int
    singleton_cuts: tuple[SingletonCutBound, ...]
    fixed_tree_dilation_hops: int | None
    maximum_fixed_directed_link_words: int | None
    maximum_fixed_directed_link_words_edge: tuple[int, int] | None
    maximum_fixed_outgoing_words_per_pe: int | None
    maximum_fixed_outgoing_words_pe: int | None
    maximum_fixed_incoming_words_per_pe: int | None
    maximum_fixed_incoming_words_pe: int | None
    maximum_fixed_directed_link_batches: int | None
    maximum_fixed_directed_link_batches_edge: tuple[int, int] | None
    maximum_fixed_outgoing_batches_per_pe: int | None
    maximum_fixed_outgoing_batches_pe: int | None
    maximum_fixed_incoming_batches_per_pe: int | None
    maximum_fixed_incoming_batches_pe: int | None
    total_fixed_batches: int | None
    dilation_epoch_bound: int | None
    axis_cut_epoch_bound: int | None
    singleton_cut_epoch_bound: int | None
    source_injection_epoch_bound: int | None
    receiver_acceptance_epoch_bound: int | None
    fixed_link_epoch_bound: int | None
    minimum_abstract_profile_epochs: int | None
    schedule_epoch_count: int | None

    def __post_init__(self) -> None:
        _require_sha256('workload_sha256', self.workload_sha256)

        profile_bound = self.abstract_profile_id is not None
        if profile_bound != (self.abstract_profile_sha256 is not None):
            raise ValueError(
                'abstract profile ID and digest must either both be present '
                'or both be absent'
            )
        if profile_bound:
            if (
                not isinstance(self.abstract_profile_id, str)
                or not self.abstract_profile_id
            ):
                raise ValueError('abstract_profile_id must be nonempty')
            _require_sha256(
                'abstract_profile_sha256',
                self.abstract_profile_sha256,
            )

        tree_bound = self.fixed_tree_set_sha256 is not None
        if tree_bound:
            _require_sha256(
                'fixed_tree_set_sha256',
                self.fixed_tree_set_sha256,
            )
        tree_metrics = (
            self.fixed_tree_dilation_hops,
            self.maximum_fixed_directed_link_words,
            self.maximum_fixed_outgoing_words_per_pe,
            self.maximum_fixed_incoming_words_per_pe,
        )
        if any((metric is not None) != tree_bound for metric in tree_metrics):
            raise ValueError(
                'fixed-tree digest and fixed-tree metrics disagree'
            )
        _require_counter_witness(
            'maximum_fixed_directed_link_words',
            self.maximum_fixed_directed_link_words,
            self.maximum_fixed_directed_link_words_edge,
        )
        _require_counter_witness(
            'maximum_fixed_outgoing_words_per_pe',
            self.maximum_fixed_outgoing_words_per_pe,
            self.maximum_fixed_outgoing_words_pe,
        )
        _require_counter_witness(
            'maximum_fixed_incoming_words_per_pe',
            self.maximum_fixed_incoming_words_per_pe,
            self.maximum_fixed_incoming_words_pe,
        )

        schedule_bound = self.schedule_sha256 is not None
        if schedule_bound:
            _require_sha256('schedule_sha256', self.schedule_sha256)
            if not tree_bound or not profile_bound:
                raise ValueError(
                    'schedule-bound report requires tree and profile bindings'
                )
        schedule_metrics = (
            self.maximum_fixed_directed_link_batches,
            self.maximum_fixed_outgoing_batches_per_pe,
            self.maximum_fixed_incoming_batches_per_pe,
            self.total_fixed_batches,
            self.schedule_epoch_count,
        )
        if any(
            (metric is not None) != schedule_bound
            for metric in schedule_metrics
        ):
            raise ValueError(
                'schedule digest and schedule-derived metrics disagree'
            )
        _require_counter_witness(
            'maximum_fixed_directed_link_batches',
            self.maximum_fixed_directed_link_batches,
            self.maximum_fixed_directed_link_batches_edge,
        )
        _require_counter_witness(
            'maximum_fixed_outgoing_batches_per_pe',
            self.maximum_fixed_outgoing_batches_per_pe,
            self.maximum_fixed_outgoing_batches_pe,
        )
        _require_counter_witness(
            'maximum_fixed_incoming_batches_per_pe',
            self.maximum_fixed_incoming_batches_per_pe,
            self.maximum_fixed_incoming_batches_pe,
        )

        profile_metrics = (
            self.dilation_epoch_bound,
            self.axis_cut_epoch_bound,
            self.singleton_cut_epoch_bound,
            self.source_injection_epoch_bound,
            self.receiver_acceptance_epoch_bound,
            self.minimum_abstract_profile_epochs,
        )
        if any(
            (metric is not None) != profile_bound
            for metric in profile_metrics
        ):
            raise ValueError(
                'profile digest and profile-derived metrics disagree'
            )
        if (self.fixed_link_epoch_bound is not None) != (
            tree_bound and profile_bound
        ):
            raise ValueError(
                'fixed-link epoch bound requires tree and profile bindings'
            )


def _maximum_with_witness(counter: Counter) -> tuple[int, object | None]:
    if not counter:
        return 0, None
    maximum = max(counter.values())
    witness = min(key for key, value in counter.items() if value == maximum)
    return maximum, witness


def _axis_cut_bounds(workload: WorkloadIR) -> tuple[AxisCutBound, ...]:
    mesh = workload.mesh
    result: list[AxisCutBound] = []
    for cut_x in range(mesh.width - 1):
        east_words = 0
        west_words = 0
        for demand in workload.demands:
            source_x, _ = mesh.coordinates(demand.source_pe)
            terminal_x = [mesh.coordinates(pe)[0] for pe in demand.terminal_pes]
            if source_x <= cut_x and any(x > cut_x for x in terminal_x):
                east_words += demand.payload_words
            if source_x > cut_x and any(x <= cut_x for x in terminal_x):
                west_words += demand.payload_words
        for direction, words in (('east', east_words), ('west', west_words)):
            result.append(
                AxisCutBound(
                    axis='x',
                    cut_index=cut_x,
                    direction=direction,
                    mandatory_words=words,
                    parallel_directed_links=mesh.height,
                    average_words_per_link_ceiling=_ceil_div(words, mesh.height),
                )
            )

    for cut_y in range(mesh.height - 1):
        south_words = 0
        north_words = 0
        for demand in workload.demands:
            _, source_y = mesh.coordinates(demand.source_pe)
            terminal_y = [mesh.coordinates(pe)[1] for pe in demand.terminal_pes]
            if source_y <= cut_y and any(y > cut_y for y in terminal_y):
                south_words += demand.payload_words
            if source_y > cut_y and any(y <= cut_y for y in terminal_y):
                north_words += demand.payload_words
        for direction, words in (('south', south_words), ('north', north_words)):
            result.append(
                AxisCutBound(
                    axis='y',
                    cut_index=cut_y,
                    direction=direction,
                    mandatory_words=words,
                    parallel_directed_links=mesh.width,
                    average_words_per_link_ceiling=_ceil_div(words, mesh.width),
                )
            )
    return tuple(result)


def _mesh_degree(workload: WorkloadIR, pe: int) -> int:
    x, y = workload.mesh.coordinates(pe)
    return (
        int(x > 0)
        + int(x + 1 < workload.mesh.width)
        + int(y > 0)
        + int(y + 1 < workload.mesh.height)
    )


def _singleton_cut_bounds(
    workload: WorkloadIR,
) -> tuple[SingletonCutBound, ...]:
    result: list[SingletonCutBound] = []
    for pe in range(workload.mesh.pe_count):
        incoming_payloads = [
            demand.payload_words
            for demand in workload.demands
            if pe in demand.terminal_pes and demand.source_pe != pe
        ]
        words = sum(incoming_payloads)
        degree = _mesh_degree(workload, pe)
        if words and degree == 0:
            raise ValueError('remote singleton demand has no boundary link')
        relaxed = _ceil_div(words, degree) if words else 0
        if incoming_payloads:
            indivisible = max(
                relaxed,
                max(incoming_payloads),
                _ceil_div(len(incoming_payloads), degree)
                * min(incoming_payloads),
            )
        else:
            indivisible = 0
        result.append(
            SingletonCutBound(
                pe=pe,
                mandatory_remote_values=len(incoming_payloads),
                mandatory_incoming_words=words,
                incoming_directed_links=degree,
                average_words_per_link_ceiling=relaxed,
                indivisible_words_per_link_lower_bound=indivisible,
            )
        )
    return tuple(result)


def compute_lower_bounds(
    workload: WorkloadIR,
    *,
    trees: tuple[MulticastTree, ...] | None = None,
    schedule: ScheduleIR | None = None,
    profile: AbstractProfile | None = None,
) -> LowerBoundReport:
    '''Compute safe bounds without treating them as a physical-cycle model.'''

    verification = None
    if schedule is not None:
        if schedule.workload != workload:
            raise ValueError('schedule workload differs from requested workload')
        if profile is None:
            raise ValueError('schedule bounds require an external abstract profile')
        verification = verify_schedule(schedule, profile=profile)
        if trees is not None and trees != schedule.trees:
            raise ValueError('explicit trees differ from schedule trees')
        trees = schedule.trees
    tree_report = (
        verify_multicast_trees(workload, trees) if trees is not None else None
    )

    mesh = workload.mesh
    shortest_dilation = max(
        (
            mesh.manhattan(demand.source_pe, terminal)
            for demand in workload.demands
            for terminal in demand.terminal_pes
        ),
        default=0,
    )
    injection: Counter[int] = Counter()
    acceptance: Counter[int] = Counter()
    for demand in workload.demands:
        if any(pe != demand.source_pe for pe in demand.terminal_pes):
            injection[demand.source_pe] += demand.payload_words
        for terminal in demand.terminal_pes:
            if terminal != demand.source_pe:
                acceptance[terminal] += demand.payload_words
    maximum_injection = max(injection.values(), default=0)
    maximum_acceptance = max(acceptance.values(), default=0)

    axis_cuts = _axis_cut_bounds(workload)
    maximum_axis_cut = max(
        (cut.average_words_per_link_ceiling for cut in axis_cuts), default=0
    )
    singleton_cuts = _singleton_cut_bounds(workload)
    maximum_singleton_relaxed = max(
        (cut.average_words_per_link_ceiling for cut in singleton_cuts), default=0
    )
    maximum_singleton_indivisible = max(
        (cut.indivisible_words_per_link_lower_bound for cut in singleton_cuts),
        default=0,
    )

    fixed_tree_dilation: int | None = None
    maximum_fixed_link_words: int | None = None
    maximum_fixed_link_words_edge: tuple[int, int] | None = None
    maximum_outgoing_words: int | None = None
    maximum_outgoing_words_pe: int | None = None
    maximum_incoming_words: int | None = None
    maximum_incoming_words_pe: int | None = None
    if trees is not None and tree_report is not None:
        fixed_tree_dilation = max(
            (
                depth
                for value_depths in tree_report.depths_by_value
                for _, depth in value_depths
            ),
            default=0,
        )
        directed_link_words: Counter[tuple[int, int]] = Counter()
        outgoing_words: Counter[int] = Counter()
        incoming_words: Counter[int] = Counter()
        for demand, tree in zip(workload.demands, trees):
            for sender, receiver in tree.edges:
                directed_link_words[(sender, receiver)] += demand.payload_words
                outgoing_words[sender] += demand.payload_words
                incoming_words[receiver] += demand.payload_words
        maximum_fixed_link_words, link_witness = _maximum_with_witness(
            directed_link_words
        )
        maximum_fixed_link_words_edge = link_witness
        maximum_outgoing_words, outgoing_witness = _maximum_with_witness(
            outgoing_words
        )
        maximum_outgoing_words_pe = outgoing_witness
        maximum_incoming_words, incoming_witness = _maximum_with_witness(
            incoming_words
        )
        maximum_incoming_words_pe = incoming_witness

    maximum_link_batches: int | None = None
    maximum_link_batches_edge: tuple[int, int] | None = None
    maximum_outgoing_batches: int | None = None
    maximum_outgoing_batches_pe: int | None = None
    maximum_incoming_batches: int | None = None
    maximum_incoming_batches_pe: int | None = None
    total_fixed_batches: int | None = None
    if schedule is not None:
        link_batches: Counter[tuple[int, int]] = Counter()
        outgoing_batches: Counter[int] = Counter()
        incoming_batches: Counter[int] = Counter()
        for batch in schedule.batches:
            link_batches[(batch.sender_pe, batch.receiver_pe)] += 1
            outgoing_batches[batch.sender_pe] += 1
            incoming_batches[batch.receiver_pe] += 1
        maximum_link_batches, link_batch_witness = _maximum_with_witness(
            link_batches
        )
        maximum_link_batches_edge = link_batch_witness
        maximum_outgoing_batches, outgoing_batch_witness = _maximum_with_witness(
            outgoing_batches
        )
        maximum_outgoing_batches_pe = outgoing_batch_witness
        maximum_incoming_batches, incoming_batch_witness = _maximum_with_witness(
            incoming_batches
        )
        maximum_incoming_batches_pe = incoming_batch_witness
        total_fixed_batches = len(schedule.batches)

    dilation_epoch_bound = None
    axis_epoch_bound = None
    singleton_epoch_bound = None
    injection_epoch_bound = None
    acceptance_epoch_bound = None
    fixed_link_epoch_bound = None
    minimum_profile_epochs = None
    if profile is not None:
        link_words_per_epoch = profile.slots_per_epoch * profile.max_batch_words
        injection_words_per_epoch = (
            profile.slots_per_epoch
            * profile.max_outgoing_batches_per_pe_slot
            * profile.max_batch_words
        )
        acceptance_words_per_epoch = (
            profile.slots_per_epoch
            * profile.max_incoming_batches_per_pe_slot
            * profile.max_batch_words
        )
        dilation_epoch_bound = (
            fixed_tree_dilation
            if fixed_tree_dilation is not None
            else shortest_dilation
        )
        axis_epoch_bound = _ceil_div(maximum_axis_cut, link_words_per_epoch)
        singleton_epoch_bound = _ceil_div(
            maximum_singleton_indivisible, link_words_per_epoch
        )
        injection_epoch_bound = _ceil_div(
            maximum_injection, injection_words_per_epoch
        )
        acceptance_epoch_bound = _ceil_div(
            maximum_acceptance, acceptance_words_per_epoch
        )
        if maximum_fixed_link_words is not None:
            fixed_link_epoch_bound = _ceil_div(
                maximum_fixed_link_words, link_words_per_epoch
            )
        terms = [
            dilation_epoch_bound,
            axis_epoch_bound,
            singleton_epoch_bound,
            injection_epoch_bound,
            acceptance_epoch_bound,
        ]
        if fixed_link_epoch_bound is not None:
            terms.append(fixed_link_epoch_bound)
        minimum_profile_epochs = max(terms)

    return LowerBoundReport(
        workload_sha256=workload_sha256(workload),
        fixed_tree_set_sha256=(
            fixed_tree_set_sha256(workload, trees)
            if trees is not None
            else None
        ),
        abstract_profile_id=profile.profile_id if profile is not None else None,
        abstract_profile_sha256=(
            abstract_profile_sha256(profile) if profile is not None else None
        ),
        schedule_sha256=(
            schedule_sha256(schedule) if schedule is not None else None
        ),
        shortest_path_dilation_hops=shortest_dilation,
        maximum_source_injection_words=maximum_injection,
        maximum_receiver_acceptance_words=maximum_acceptance,
        maximum_axis_cut_average_words_per_link=maximum_axis_cut,
        axis_cuts=axis_cuts,
        maximum_singleton_cut_average_words_per_link=maximum_singleton_relaxed,
        maximum_singleton_cut_indivisible_words_per_link=(
            maximum_singleton_indivisible
        ),
        singleton_cuts=singleton_cuts,
        fixed_tree_dilation_hops=fixed_tree_dilation,
        maximum_fixed_directed_link_words=maximum_fixed_link_words,
        maximum_fixed_directed_link_words_edge=maximum_fixed_link_words_edge,
        maximum_fixed_outgoing_words_per_pe=maximum_outgoing_words,
        maximum_fixed_outgoing_words_pe=maximum_outgoing_words_pe,
        maximum_fixed_incoming_words_per_pe=maximum_incoming_words,
        maximum_fixed_incoming_words_pe=maximum_incoming_words_pe,
        maximum_fixed_directed_link_batches=maximum_link_batches,
        maximum_fixed_directed_link_batches_edge=maximum_link_batches_edge,
        maximum_fixed_outgoing_batches_per_pe=maximum_outgoing_batches,
        maximum_fixed_outgoing_batches_pe=maximum_outgoing_batches_pe,
        maximum_fixed_incoming_batches_per_pe=maximum_incoming_batches,
        maximum_fixed_incoming_batches_pe=maximum_incoming_batches_pe,
        total_fixed_batches=total_fixed_batches,
        dilation_epoch_bound=dilation_epoch_bound,
        axis_cut_epoch_bound=axis_epoch_bound,
        singleton_cut_epoch_bound=singleton_epoch_bound,
        source_injection_epoch_bound=injection_epoch_bound,
        receiver_acceptance_epoch_bound=acceptance_epoch_bound,
        fixed_link_epoch_bound=fixed_link_epoch_bound,
        minimum_abstract_profile_epochs=minimum_profile_epochs,
        schedule_epoch_count=(
            verification.epoch_count if verification is not None else None
        ),
    )
