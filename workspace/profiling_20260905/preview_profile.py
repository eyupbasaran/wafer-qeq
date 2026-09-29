"""Inspect the first three completed captures; repetition is explicitly pending."""
import argparse
import json
from pathlib import Path

import numpy as np
import analyze_profile as a


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    records,arrays,timing={},{},{}
    for run in a.RUNS[:3]:
        folder=args.root/'captures'/run
        record=json.loads((folder/'result.json').read_text())
        a.require(record['status']=='validated' and record['mode']==run.split('-',1)[1], 'Capture status/mode mismatch')
        a.require(record['raw_sha256']==a.digest(folder/'raw.npz'),'Raw capture hash mismatch')
        a.require(record['package_manifest_sha256']==a.digest(args.root/'package_manifest.json'),'Package provenance mismatch')
        with np.load(folder/'raw.npz',allow_pickle=False) as raw:
            arrays[run]={k:raw[k].copy() for k in raw.files}
        records[run]=record
        timing[run]=a.validate_arrays(arrays[run])
        a.require(record['validation']['full_solve_cycles']==timing[run]['envelope'],'Reported cycle mismatch')
    for run in a.RUNS[1:3]:
        for field in a.PARITY_FIELDS+('path_audit',):
            a.require(a.bit_equal(arrays[a.RUNS[0]][field],arrays[run][field]),f'Bitwise science parity failed: {run}/{field}')
        a.require(records[run]['input_hashes']==records[a.RUNS[0]]['input_hashes'],'Input hash mismatch')
    a.validate_profile(arrays['1-off'],False)
    schema=json.loads((args.root/'generated/profile_schema.json').read_text())
    a.check_schema(schema)
    p=a.validate_profile(arrays['2-on'],True)
    cats=[{'category':i,'name':schema['categories'][str(i)],
           'mean_pe_cycles':float(p['categories'][:,i].mean()),
           'percent_of_summed_pe_duration':100*float(p['categories'][:,i].sum())/float(p['duration'].sum())}
          for i in range(15)]
    scalars=[{'phase':phase,'name':schema['solver_phases'][str(phase)],
              'calls':a.SCALAR_COUNTS[phase],
              'mean_pe_cycles':float(p['scalar'][:,i].mean()),
              'percent_of_summed_pe_duration':100*float(p['scalar'][:,i].sum())/float(p['duration'].sum())}
             for i,phase in enumerate(a.SCALAR_COUNTS)]
    preview={'status':'preliminary-single-profile-repetition-pending',
             'first_three_scientific_bitwise_parity':True,
             'exact_profile_sequence_and_additivity':True,
             'source_root':str(args.root.absolute()),
             'cycles':{run:timing[run]['envelope'] for run in a.RUNS[:3]},
             'on_versus_off_percent':100*(p['envelope']/timing['1-off']['envelope']-1),
             'categories':cats,'scalar_phases':scalars,
             'caveat':'Instrumented correctness-audited solver. Repeated-run validation is pending.'}
    with args.output.open('x') as f:
        json.dump(preview,f,indent=2)
    print(json.dumps(preview,indent=2))


if __name__=='__main__':
    main()
