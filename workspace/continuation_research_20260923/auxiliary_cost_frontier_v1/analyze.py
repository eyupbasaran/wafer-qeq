"""Saved JSON/source bookkeeping only; no NumPy, solver, SDK or network imports."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PINS = {
    'continuation_research_20260923/auxiliary_phase_ledger_v1/result-v1/result.json': '232502b393b752e66acf60394164788b36896543a869ac3698a647121c564b0c',
    'continuation_research_20260911/native_checkpoint_v1/phase_ledger/evidence-v2/result.json': 'a16838b7d023beab09185a57877f2767c91b7e5812c0aaf80251b931ca8bbabb',
    'continuation_research_20260923/matched_ordinary_checkpoint_screen_v1/paired-comparison-v1.json': '83cb59d1fa7f19cf7a9e15b5a797e5326b5b01d75e2bd2ea83f75c5062475b81',
    'continuation_research_20260911/native_reduction_packing_v1/comparison-v1.json': '6fd0ad72a097003fbf307dccba1a79a6fe12bcc7a4ad8af03548b40d86a69603',
    'continuation_research_20260911/native_checkpoint_scalar_v1/review/device-evidence-v1/result.json': 'c80e9ff54229675f64ed6be00443d363b10a64b6530f22eb9fee5e46f29ab12b',
    'continuation_research_20260923/row_owned_1d_baseline_v1/exact_gather_comparison_v1/result-v1.json': '7d2df17644b127f4b4e637d15cee526635b61c244b1a185de765dc998ba63143',
}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def identity(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


class Reader:
    def __init__(self):
        self.inputs = {}

    def raw(self, name):
        path = (ROOT / name).resolve()
        need(path.is_relative_to(ROOT) and path.is_file() and not path.is_symlink(), 'Local regular input')
        need(path.stat().st_size < 8 * 1024**2, 'Small source/JSON only')
        raw = path.read_bytes()
        self.inputs[name] = identity(raw)
        if name in PINS:
            need(self.inputs[name]['sha256'] == PINS[name], 'Pinned input ' + name)
        return raw

    def get(self, name):
        return json.loads(self.raw(name))

    def verify(self):
        for name, pin in self.inputs.items():
            need(identity((ROOT / name).read_bytes()) == pin, 'Input changed ' + name)


def phase_widths(catalog, parts):
    widths = Counter()
    for name, count in parts:
        need(type(count) is int and count >= 0, 'Nonnegative phase multiplicity')
        for phase in catalog[name]:
            widths[len(phase['sums'])] += count
    return widths


def projected_widths(catalog, row):
    widths = phase_widths(catalog, [('projected_setup', 1),
        ('projected_checkpoint', row['checkpoints']),
        ('projected_update_before_branch', row['updates']),
        ('constrained_preconditioner', row['preconditioners'])])
    reconcile(widths, row)
    return widths


def reconcile(widths, row):
    need(sum(widths.values()) == row['prospective_sum_phases'], 'Phase count reconciliation')
    need(sum(w*n for w, n in widths.items()) == row['logical_scalar_sums'], 'Logical scalar reconciliation')


def timestamp(words):
    need(len(words) == 3 and all(type(w) is int and 0 <= w < 65536 for w in words), 'Three uint16 timestamp words')
    return sum(w << (16*i) for i, w in enumerate(words))


def conditional_interval(h_difference, phase_saving, csum_bounds, v_bounds):
    lo, hi = csum_bounds
    vl, vh = v_bounds
    need(0 <= lo <= hi and vl <= vh and phase_saving >= 0, 'Ordered hypothetical bounds')
    return [h_difference - phase_saving*hi + vl, h_difference - phase_saving*lo + vh]


def run(output):
    reader = Reader()
    aux, old, pair, packing, scalar, exact = [reader.get(p) for p in PINS]
    need(aux['status'] == 'PASS_RELIABLE_AUXILIARY_SAVED_PHASE_LEDGER', 'Auxiliary ledger status')
    need(old['status'] == 'PASS_SOURCE_CONDITIONED_PHASE_LEDGER', 'Original ledger status')
    need(pair['status'] == 'PASS_ONE_MATCHED_OPERATOR_PAIR_EXTRACTION', 'Matched product pair')
    need(pair['source_files_changed'] == ['hypersparse_spmv/pe.csl'] and pair['unchanged_source_files'] == 1008, 'Matched source scope')
    need([f['step'] for f in old['frames']] == list(range(997, 1017)), 'Fixed twenty frames')
    need([f['step'] for f in aux['frames']] == list(range(997, 1017)), 'Same twenty auxiliary frames')
    costs = {}
    for arm, directory in [('ordinary', 'matched_ordinary_checkpoint_screen_v1'), ('compensated', 'compensated_checkpoint_screen_v1')]:
        record = pair['records'][arm]
        words = record['root_time_words']
        cycles = (timestamp(words[3:]) - timestamp(words[:3])) % (1 << 48)
        need(cycles == record['instrumented_cycles'] > 0, 'Reconstruct root interval')
        base = 'continuation_research_20260923/' + directory
        audit = reader.get(base + '/final-audit-v1/result.json')
        protocol = reader.get(base + '/runtime_control_v1/runtime-v1/retrieved/output/call-1-protocol.json')
        need(audit['native_protocol_custody_proven'] is True and audit['all_results_acknowledged'] is True, 'Prior audited custody')
        need(audit['runtime_receipt_sha256'] == record['runtime_receipt_sha256'], 'Receipt identity join')
        need(audit['geometry'] == [40, 25] and protocol['instrumented_cycles'] == cycles, 'Geometry/cycle join')
        costs[arm] = cycles
    need(pair['records']['ordinary']['input_bits_sha256'] == pair['records']['compensated']['input_bits_sha256'], 'Same saved q55')
    capture = reader.get('continuation_research_20260923/matched_ordinary_checkpoint_screen_v1/paired-comparison-capture-v1/result.json')
    need(capture['passed'] and capture['known_terminated'] and capture['returncode'] == 0, 'Pair extraction completed')
    for path in ['continuation_research_20260911/reliable_auxiliary_v1/PLAN.md',
                 'continuation_research_20260911/linear_q_v1/candidate/core.py',
                 'continuation_research_20260923/auxiliary_phase_ledger_v1/PROTOCOL.md',
                 'continuation_research_20260911/native_checkpoint_scalar_v1/RESULT.md',
                 'continuation_research_20260911/native_reduction_packing_v1/RESULT.md']:
        reader.raw(path)
    catalog = old['phase_catalog']
    frame_widths = {}
    for frame in old['frames']:
        linear = projected_widths(catalog, frame['linear_q_v1'])
        h = frame['aux_seeded_projection_v1']
        hybrid = projected_widths(catalog, h['projected_correction'])
        hybrid.update(phase_widths(catalog, [('charge_reconstruction', 1)]))
        for rhs in ('s', 't'):
            hybrid.update(phase_widths(catalog, [('auxiliary_initialization', 1), ('auxiliary_update', h['auxiliary'][rhs]['updates'])]))
        reconcile(hybrid, h)
        frame_widths[frame['step']] = {'linear_q': linear, 'hybrid': hybrid}
    groups = {}
    for group, record in aux['groups'].items():
        methods = {}
        for name, row in record['methods'].items():
            widths = Counter()
            if name == 'reliable_auxiliary':
                widths.update({int(k): v for k, v in row['phase_width_counts'].items()})
            else:
                for step in record['steps']:
                    widths.update(frame_widths[step][name])
            reconcile(widths, row)
            need(row['ordinary_H'] + row['accurate_H'] == row['total_H'], 'H counts')
            methods[name] = dict(ordinary_H=row['ordinary_H'], accurate_H=row['accurate_H'],
                phases=row['prospective_sum_phases'], logical_sums=row['logical_scalar_sums'],
                phase_width_counts=dict(sorted(widths.items())),
                illustrative_H_proxy_cycles=row['ordinary_H']*costs['ordinary']+row['accurate_H']*costs['compensated'])
        comparisons = {}
        for a, b in [('hybrid', 'linear_q'), ('reliable_auxiliary', 'linear_q'), ('reliable_auxiliary', 'hybrid')]:
            ma, mb = methods[a], methods[b]
            dh, da = ma['ordinary_H']-mb['ordinary_H'], ma['accurate_H']-mb['accurate_H']
            phase_saving = mb['phases']-ma['phases']
            hdiff = ma['illustrative_H_proxy_cycles']-mb['illustrative_H_proxy_cycles']
            key = a + '_minus_' + b
            need(record['symbolic_cost_difference_coefficients'][key] == dict(Ch=dh, Caccurate=da, Csum=-phase_saving), 'Saved symbolic difference')
            comparisons[key] = dict(ordinary_H_difference=dh, accurate_H_difference=da,
                phase_saving=phase_saving, phase_width_difference={w: ma['phase_width_counts'].get(w, 0)-mb['phase_width_counts'].get(w, 0) for w in (1, 2, 3)},
                illustrative_H_difference_cycles=hdiff,
                equal_phase_break_even_cycles_if_deltaV_zero=hdiff/phase_saving,
                break_even_as_fraction_ordinary_interval=hdiff/phase_saving/costs['ordinary'],
                full_difference_measured_interval=None,
                full_difference_interval_reason='Csum1/2/3 and deltaV are unmeasured; single-q H intervals do not bound all historical products.',
                conditional_equal_phase_interval_formula='[A - phase_saving*S_hi + V_lo, A - phase_saving*S_lo + V_hi]',
                width_resolved_formula='delta_H + sum_w(phase_width_difference[w]*Csum_w) + deltaV')
        groups[group] = dict(steps=record['steps'], methods=methods, comparisons=comparisons)
    need(packing['PEs'] == 64 and packing['sessions'] == 1, 'Old reduction geometry')
    need(exact['all3000_output_words_bitwise_equal'] is True, 'Exact gather comparison scope')
    result = dict(status='PASS_SAVED_EVIDENCE_CONDITIONAL_COST_FRONTIER',
        schema='qeq-auxiliary-cost-frontier-v1', groups=groups,
        observed_matched_q55_40x25_operator_intervals_cycles=costs,
        arithmetic_proxy_warning='Historical ordinary products are host CSR and accurate products full-row Kahan; observed costs are a single SDK2D ordinary/directional-Neumaier q55 pair. Substitution is a scenario, not calibrated historical/native trajectory cost.',
        Csum_40x25_width1_cycles=None, Csum_40x25_width2_cycles=None, Csum_40x25_width3_cycles=None,
        unpriced_costs=['local vector/history work', 'finite/positivity/error consensus', 'barriers not already in an H interval', 'residency/setup', 'native branch and iteration changes'],
        excluded_measurements=dict(reduction_packing_8x8=packing,
            scalar_checkpoint_3000_entries_8x8=dict(source_status=scalar['status'], cycles_per_call=69068, reason='Whole scalar/projection/checkpoint-like path on64PEs, not an isolated40x25SUM; strict bitwise audit failed on one sqrt.'),
            fullrow_exact_gather=dict(accurate_interval_cycles=exact['root_interval']['exact_gather_cycles'], reason='Different1D row arithmetic and wrapper; no matched1D ordinary cost or historical trajectory equivalence. Not mixed with2D ordinary cost.')),
        history_scope='Twenty prescribed solver-only water3000 frames997-1016, private temporal histories; bootstrap997-1000/evaluation1001-1016. Not current cold frame997 P1/P2 selective-Neumaier solvers or coupledMD.',
        conclusions=dict(auxiliary_dominance_established=False, auxiliary_ruled_out=False,
            current_native_projected_choice_established=False,
            native_full_solver_speedup_proven=False, physical_performance_proven=False,
            missing_highest_value_measurement='40x25 native1/2/3-laneSUM callback cost under the intended resident reduction implementation, plus separately priced local projections/guards.'),
        scientific_solves=0, H_applications=0, scientific_array_reads=0, network_connections=0,
        sources=reader.inputs, analysis_source=identity(Path(__file__).read_bytes()))
    reader.verify()
    output.mkdir()
    with (output/'result.json').open('x', encoding='utf-8') as f:
        json.dump(result, f, indent=2, allow_nan=False)
    text = report(result)
    with (output/'REPORT.md').open('x', encoding='utf-8', newline='\n') as f:
        f.write(text)
    reader.verify()
    print(json.dumps(dict(status=result['status'], output=str(output.resolve()), result=identity((output/'result.json').read_bytes()))))


def report(result):
    allgroup = result['groups']['all']
    lines = ['# The auxiliary formulation remains unpriced, not disproved', '',
        'The saved evidence cannot rank complete native solvers. The matched3,000-row operator pair exists, but an independently qualified40x25 scalar-SUM timing does not. The old8x8 timings cannot fill that gap. Unpriced vector, guard and setup costs also leave the total cost difference without a finite evidence-backed interval.', '',
        '## A useful conditional threshold', '',
        'As an explicitly illustrative substitution, use ordinary H=242,147cycles and accurate H=345,282cycles from the matched saved-q55 2D operator pair. These are one instrumented interval perarm, not pure arithmetic costs, distributions or bounds for all inputs. The historical accepted host trajectories used CSR ordinary products and full-row Kahan checkpoints; changing them to the measured kernels can change both endpoints and counts.', '',
        '| Historical full window997-1016 | OrdinaryH | AccurateH | PackedSUM phases | H-only proxycycles |',
        '|---|---:|---:|---:|---:|']
    for name, row in allgroup['methods'].items():
        lines.append(f"| {name} | {row['ordinary_H']:,} | {row['accurate_H']:,} | {row['phases']:,} | {row['illustrative_H_proxy_cycles']:,} |")
    lines += ['', 'Assuming equal cost S for every packed phase and equal omitted costs(deltaV=0), the pairwise break-even values are:', '',
        '| Window | Candidate minus comparator | Extra H-proxycycles(A) | Saved phases(N) | Break-even S=A/N |',
        '|---|---|---:|---:|---:|']
    for group, g in result['groups'].items():
        for name, c in g['comparisons'].items():
            lines.append(f"| {group} | {name} | {c['illustrative_H_difference_cycles']:,} | {c['phase_saving']:,} | {c['equal_phase_break_even_cycles_if_deltaV_zero']:,.2f} |")
    lines += ['', 'A positive difference means the candidate is more expensive. It wins only when A-N*S+deltaV<0. Negative break-even means it already has a lower H proxy and fewer phases in that historical window, before omitted costs.', '',
        'Against allthree historical choices, the full-window equal-S/zero-deltaV scenario selects linear-q below the hybrid/linear crossing, hybrid until the auxiliary/hybrid crossing, then auxiliary. Beating linear-q alone does not make auxiliary the best choice. These crossings are conditional scenario boundaries, not measured speedups.', '',
        '## Honest intervals and distinct reduction widths', '',
        'For any prospectively justified S in[Slo,Shi] and deltaV in[Vlo,Vhi], the difference interval is[A-N*Shi+Vlo, A-N*Slo+Vhi]. Neither interval is presently measured. Each method has nonnegative omitted costs, but their difference can have either sign and has no supplied finite bound; settingdeltaV=0 is an assumption, not cancellation.', '',
        'The complete saved schedules give these exact widthcounts:', '',
        '| Method | One-lane | Two-lane | Three-lane |', '|---|---:|---:|---:|']
    for name, row in allgroup['methods'].items():
        lines.append('| '+name+' | '+' | '.join(f"{row['phase_width_counts'].get(w, 0):,}" for w in (1, 2, 3))+' |')
    lines += ['', 'Thus auxiliary minus linear equals177,377,128 -3940*S1 -668*S2 -60*S3 +deltaV under the stated H proxy. Auxiliary minus hybrid equals144,942,827 -1222*S1 -250*S2 -27*S3 +deltaV. Counts were reconstructed from saved source-conditioned phase catalogs and reconciled to the original logical-sum and phase totals.', '',
        '## Exclusions that prevent a misleading conclusion', '',
        '- The8x8 packing intervals10,654/7,665/6,113cycles include wrappers. Neither direct substitution nor subtraction/division creates a40x25 SUM latency.',
        '- The69,068cycle scalar/checkpoint-like test processed3,000entries on64PEs. It is not a40x25 reduction measurement and its strict exact-bit numeric qualification failed at one sqrt.',
        '- The1D exact-gather accurateH interval502,320cycles lacks a matched1D ordinary interval. Mixing it with the2D ordinary242,147cycles silently changes ownership, arithmetic and timing boundaries.',
        '- Repeating a standaloneH interval may repeatedly charge wrapperwork that a resident solver shares. Excluding finite checks in only one arm is equally invalid.',
        '- The historical20-frame trajectories, private predictors, strict5e-7online gate and full-rowKahan arithmetic differ from the current cold solver and recent1e-6online controls. Neighboring frames are not independent chemical generalization.',
        '- The ledger covers a legal macro-operation packing schedule, not the optimal possible schedule; it gives no credit for a different batched two-RHS algorithm.', '',
        '## Decision', '',
        'Do not port the auxiliary solver solely from this calculation. First measure1/2/3-laneSUM completion costs at40x25 using the intended resident collective, preserving guards and separately timing local projection/validation work. This is the highest-value missing measurement for the formulation question. A complete accepted resident solve remains necessary for any application-level claim.', '',
        'If those costs and bounded omitted-cost differences lie below the hybrid/linear boundary, the historical projected linear solver is favored by this scenario. Above that boundary, the existing auxiliary-seeded projected hybrid is the first alternative to test; pure auxiliary requires the much higher auxiliary/hybrid crossing. Apply the same improvedH kernel and acceptance opportunity to every comparator. No endpoint or trajectory rerun occurred here.', '',
        '## Reproduction and sources', '',
        'Run analyze.py with a fresh --output directory. The accompanying JSON contains exact source paths, byte counts, SHA-256 identities, all group calculations and scope flags. Inputs were checked before and after the calculation. No solver, reference, matrix product, compiler, simulator or network operation was invoked.', '']
    for name, pin in result['sources'].items():
        lines.append(f"- `{name}`: `{pin['sha256']}` ({pin['bytes']}bytes).")
    return '\n'.join(lines)+'\n'


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--output', type=Path, required=True)
    args = ap.parse_args()
    run(args.output)
