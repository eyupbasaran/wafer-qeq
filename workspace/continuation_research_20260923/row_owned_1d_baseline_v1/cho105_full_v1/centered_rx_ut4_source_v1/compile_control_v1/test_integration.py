"""Exact existing actual-package/lifecycle stub harness for this new sibling."""
import hashlib,sys,types,unittest
import derive as d
P=d.CHO/'centered_auxiliary_source_v1/compile_control_v1/test_integration.py'
raw=P.read_bytes()
d.need(hashlib.sha256(raw).hexdigest()=='9cc173f0135829e06c637a5cead5399f27038e02ccf85ea3bf190118a3065233','Frozen actual lifecycle test harness')
text=raw.decode()
d.need(text.count('import derive as d')==1,'Exact test dependency injection')
text=text.replace('import derive as d','# injected new sibling derivative')
text=text.replace("stage/'tests-v1'","stage/'tests-v2'").replace("stage/'tests-v1/result.json'","stage/'tests-v2/result.json'").replace("d.HERE/'tests-v1/result.json'","d.HERE/'tests-v2/result.json'")
scope={'__name__':'rx_ut4_actual_integration','__file__':str(P),'d':d}
exec(compile(text,str(P)+':rx-ut4','exec'),scope)
Integration=scope['Integration']
if __name__=='__main__':unittest.main()
