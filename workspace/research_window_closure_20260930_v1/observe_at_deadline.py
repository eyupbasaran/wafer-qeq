"""One deadline-only pinned read-only VM observation; no science/shutdown."""
from datetime import datetime,timezone
import hashlib,importlib.util,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
SOURCE=ROOT/'fsai_native_compile_20260929_v1/observe_once.py'
PIN='7fdbd0a7fc65560e429fc4452c36684fdd14972e97d8ccc586b3bd9dc83d9980'
def main():
    assert datetime.now(timezone.utc)>=datetime(2026,9,30,5,0,tzinfo=timezone.utc),'Deadline not reached; no observation yet'
    assert not (HERE/'closure-v1').exists(),'Fresh capture; no blind retry'
    raw=SOURCE.read_bytes();assert hashlib.sha256(raw).hexdigest()==PIN
    spec=importlib.util.spec_from_file_location('pinned_deadline_observer',SOURCE)
    module=importlib.util.module_from_spec(spec);exec(compile(raw,str(SOURCE),'exec'),module.__dict__)
    # Rebind only local output destination. All remote source, command and identity
    # assertions remain byte-identical to the reviewed observer.
    module.HERE=HERE;sys.argv=[str(SOURCE),'closure-v1'];module.main()
if __name__=='__main__':main()
