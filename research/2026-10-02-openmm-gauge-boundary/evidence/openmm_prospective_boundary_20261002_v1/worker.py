"""Official public-API two-target witness at registered held-out sizes."""
import importlib.util
import json
from pathlib import Path
import sys
R=Path(__file__).resolve().parent;W=R.parent
s=importlib.util.spec_from_file_location('official_fixture',W/'openmm_official_response_challenge_20261002_v1/worker.py')
P=importlib.util.module_from_spec(s);s.loader.exec_module(P)

def main():
    n=int(sys.argv[1]);group=sys.argv[2];rep=int(sys.argv[3]);pro=json.loads((R/'protocol.json').read_text())
    assert n in pro['n_values'] and group in pro['groups'] and rep in pro['replicates'] and P.mm.__version__=='8.6.1'
    method='cg' if group=='cg-warm' else 'pcg';indices=[-1] if group=='pcg-cold-control' else pro['sequence_indices']
    owners=None
    for point,index in enumerate(indices):
        u=P.VOLT+index*pro['half_increment']
        if owners is None:owners=P.create(n,u,0.,1.,method)
        else:
            for plane in range(2):owners[1].setElectrodeParameters(plane,owners[4][plane],-u if plane==0 else u,.08,0.)
            owners[1].updateParametersInContext(owners[3])
        q=list(owners[1].getCharges(owners[3]).value_in_unit(P.unit.elementary_charge))
        assert owners[3].getStepCount()==0
        alpha,nx,ny,nz=owners[1].getPMEParametersInContext(owners[3])
        assert (nx,ny,nz)==(4*n,4*n,128)
        print(json.dumps({'n':n,'N':2*n*n,'group':group,'replicate':rep,'point':point,'index':index,'method':method,
            'target_low':-u,'target_high':u,'tolerance':1e-4,'mesh':[nx,ny,nz],'alpha_reported':str(alpha),
            'platform':'Reference','version':P.mm.__version__,'step_count':0,'charges_e':q}),flush=True)
if __name__=='__main__':main()
