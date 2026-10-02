"""Preserve failed v1; add the required upstream serialization include path."""
import importlib.util
from pathlib import Path
ROOT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('original_driver',ROOT/'driver.py')
D=importlib.util.module_from_spec(spec);spec.loader.exec_module(D)
original_run=D.B.G.run

def with_include(name,args,seconds,**kwargs):
    if name.startswith('driver-compile-'):
        variant=name[len('driver-compile-'):]
        source=ROOT/('source-pristine' if variant=='original' else 'source-repaired')
        args=list(args)
        args.insert(args.index(ROOT/'static_driver.cpp'),'-I'+str(source/'serialization/include'))
        name+='-v2'
    return original_run(name,args,seconds,**kwargs)

D.B.G.run=with_include
if __name__=='__main__':D.main()
