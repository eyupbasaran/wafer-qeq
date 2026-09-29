"""Pinned same-depth actual package/prepare/lifecycle test, subprocess stub only."""
import ast,contextlib,io,json,tempfile,types,unittest
from pathlib import Path
import derive as d
PARENT=d.BASE/'packing_tax_compile_v1/test_integration.py'
SHA='a0ac2015a9776477b0e2f9b9da7bf1d067596bfc615b08d8463751e57836a86a'
raw=d.pin(PARENT,SHA).decode()
raw=raw.replace("SHA='883656d3a91b9a0f2b40d37cb25135deb69e918a0a18b47fe9d1852ea509183b'",'SHA='+repr(d.CANDIDATE_SHA),1)
raw=raw.replace('packing-compile-integration-','descriptor-compile-SYNTHETIC-')
raw=raw.replace("'tests-v1/result.json'","'tests-v2/result.json'")
raw=raw.replace("{'cases':14,'capacity':1276}","{'cases':14,'capacity':1276,'descriptor_capacity':834}")
raw=raw.replace("if __name__=='__main__':unittest.main()",'')
exec(compile(raw,str(PARENT)+'#exact-ABI2-test-adaptation','exec'),globals())
if __name__=='__main__':unittest.main()
