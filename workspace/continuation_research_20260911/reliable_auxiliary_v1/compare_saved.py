"""JSON-only comparison of three independently qualified saved sequences."""
import argparse
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PRIOR = HERE.parent / 'aux_seeded_projection_v1/comparison-v1/comparison.json'
PRIOR_SHA = '51657463150bd09daeec467cf528f1af7e2bf52efe07439bce944e0e1b00ffab'


def need(ok, label):
    if not ok:
        raise ValueError(label)


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def read(path, pin):
    need(sha(path) == pin, 'Pinned saved JSON ' + path.name)
    return json.loads(path.read_bytes())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('audit', 'outer', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    for name in ('audit-sha256', 'outer-sha256'):
        parser.add_argument('--' + name, required=True)
    args = parser.parse_args()
    args.output.mkdir(exist_ok=False)
    audit = read(args.audit, args.audit_sha256)
    outer = read(args.outer, args.outer_sha256)
    prior = read(PRIOR, PRIOR_SHA)
    need(outer['passed'] and outer['known_terminated'] and outer['returncode'] == 0
         and outer['processes'] == 1 and outer['failure'] is None,
         'Clean complete independent audit')
    need(not (args.audit.parent / 'final_resource_failure.json').exists(),
         'No invalidating final resource failure')
    need(audit['audit_correctness_pass'] and audit['scientific_sequence_quality_pass'],
         'Same-quality accepted complete auxiliary sequence')
    need([f['step'] for f in audit['frames']] == list(range(997, 1017)),
         'Exact complete common sequence')
    need(prior['status'] == 'PASS_AUDITED_JSON_COMPARISON'
         and prior['scientific_sequence_quality_pass'], 'Existing qualified comparators')
    groups = {}
    for window, size in (('bootstrap', 4), ('evaluation', 16), ('all', 20)):
        old, new = prior['groups'][window], audit['groups'][window]
        need(old['frames'] == size and old['comparison_quality_valid']
             and new['dependent_valid_frames'] == size, 'Eligible entire window')
        cc = new['candidate_counts']
        cc = cc.get('counts', cc)
        aux, charge, extra = (cc[g] for g in ('auxiliary', 'charge', 'extra'))
        updates, invocations = aux['completed_updates'], aux['pcg_invocations']
        csr = aux['source_returned_matvecs']
        residuals = aux.get('fresh_residual_H_products', 0)
        checks = charge['H32_checkpoint']
        reductions = aux['logical_sum_reductions'] + charge['global_scalar_reductions_fp32'] + extra['reconstruction_reductions']
        need(csr == updates + invocations, 'Independent ordinary H recount')
        need(csr + residuals + checks == new['total_candidate_H'], 'Independent all H recount')
        need(reductions == new['total_logical_reductions'], 'Independent reduction recount')
        need(reductions == 2 * (updates + invocations) + residuals + 3 * size + 9 * checks,
             'Nonzero-source and charged-check normal-path reduction identity')
        methods = {
            'linear_q': dict(ordinary_H=old['linear_correction_H'], kahan_H=old['linear_check_H'],
                             total_H=old['linear_H'], logical_scalar_reductions=old['linear_logical_reductions']),
            'hybrid': dict(ordinary_H=old['hybrid_aux_H'] + old['hybrid_correction_H'],
                           kahan_H=old['hybrid_check_H'], total_H=old['hybrid_H'],
                           logical_scalar_reductions=old['hybrid_logical_reductions']),
            'reliable_auxiliary': dict(ordinary_H=csr, kahan_H=residuals + checks,
                                       total_H=csr + residuals + checks,
                                       logical_scalar_reductions=reductions,
                                       fresh_auxiliary_H=residuals, charge_check_H=checks,
                                       completed_updates=updates, pcg_invocations=invocations)
        }
        for record in methods.values():
            need(record['ordinary_H'] + record['kahan_H'] == record['total_H'], 'Separate H classes')
        groups[window] = dict(frames=size, comparison_quality_valid=True, methods=methods)
    pins = {args.audit.as_posix(): args.audit_sha256, args.outer.as_posix(): args.outer_sha256,
            PRIOR.as_posix(): PRIOR_SHA}
    for name, pin in pins.items():
        need(sha(Path(name)) == pin, 'Saved evidence unchanged after comparison')
    result = dict(status='PASS_THREE_QUALIFIED_SAVED_SEQUENCES', groups=groups, inputs=pins,
                  script_sha256=sha(Path(__file__)), H_products=0, solver_calls=0,
                  native_speedup_claim=False, novelty_claim=False,
                  caveats=[
                      'One repeatedly inspected prescribed water3000 trajectory window; no held-out or coupled-MD claim.',
                      'The full sequence includes all four startup frames and every paid failed checkpoint.',
                      'Ordinary CSR and canonical Kahan H products have different costs; counts are not native cycles.',
                      'Logical scalar reductions are not equivalently packed native communication phases.',
                      'All methods pass the current algebraic charge gates, not a demonstrated force/energy accuracy requirement.'
                  ])
    with (args.output / 'comparison.json').open('x', encoding='utf8') as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
        stream.write('\n')
    print(json.dumps(groups, indent=2))


if __name__ == '__main__':
    main()
