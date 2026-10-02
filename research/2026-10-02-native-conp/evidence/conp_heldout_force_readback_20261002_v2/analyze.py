"""Run preserved independent v1 audit on the newly qualified v2 namespace."""
import importlib.util
import json
from prepare import ROOT,sha

P=ROOT.parent/'conp_heldout_force_readback_20261002_v1/analyze.py'
spec=importlib.util.spec_from_file_location('preserved_independent_force_audit',P);A=importlib.util.module_from_spec(spec);spec.loader.exec_module(A)
assert A.ROOT==ROOT
if __name__=='__main__':
    with (ROOT/'AUDITOR_DEPENDENCY.json').open('x',encoding='utf-8') as f:json.dump({'analyzer':str(P),'analyzer_sha256':sha(P),'wrapper_sha256':sha(ROOT/'analyze.py'),'v2_qualification_sha256':sha(ROOT/'QUALIFICATION.json')},f,indent=2)
    A.main()
