"""Use the previously successful official Reference construction, not new native code."""
import gc
import importlib.util
import json
from pathlib import Path
import sys
R=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('preserved_official_builder',R.parent/'openmm_official_response_challenge_20261002_v1/worker.py')
P=importlib.util.module_from_spec(spec);spec.loader.exec_module(P)

def main():
    name,method,mode=sys.argv[1:]
    pro=json.loads((R/'protocol.json').read_text());c=next(x for x in pro['new_fixtures'] if x['name']==name)
    assert method in ['matrix','cg','pcg'] and mode in ['warm','cold','qualification']
    assert (method=='matrix')==(mode=='qualification') and P.mm.__version__=='8.6.1'
    n=4 if method=='matrix' else 128;owners=None
    for point,index in enumerate([0] if n==4 else pro['sequence_indices']):
        u=c['bias_volts']*P.VOLT+index*8e-4;gauge=c['gauge_volts']*P.VOLT
        if owners is None or mode=='cold':
            owners=None;gc.collect();owners=P.create(n,u,gauge,1.01,method)
        else:
            for plane in range(2):owners[1].setElectrodeParameters(plane,owners[4][plane],gauge+(-u if plane==0 else u),.08*(1 if plane==0 else 1.01),0)
            owners[1].updateParametersInContext(owners[3])
        q=list(owners[1].getCharges(owners[3]).value_in_unit(P.unit.elementary_charge))
        assert len(q)==2*n*n and owners[3].getStepCount()==0
        print(json.dumps({'fixture':name,'method':method,'mode':mode,'point':point,'index':index,'n':n,'N':2*n*n,
            'width_factor':1.01,'half_potential_kj_mol_e':u,'gauge_kj_mol_e':gauge,
            'target_low_kj_mol_e':gauge-u,'target_high_kj_mol_e':gauge+u,
            'step_count':0,'platform':'Reference','version':P.mm.__version__,'charges_e':q}),flush=True)
if __name__=='__main__':main()
