"""One bounded --help query of the installed sibling cslc-driver."""
from pathlib import Path
import compiler_help_once as base

def replace_once(text, old, new):
    if text.count(old) != 1: raise ValueError('Exact inherited query anchor')
    return text.replace(old, new, 1)

def main(hidden=False):
    flag='--help-hidden' if hidden else '--help'
    remote_name='compiler-backend-hidden-help-v1' if hidden else 'compiler-backend-help-v1'
    query=replace_once(base.REMOTE, 'qeq-resident-pcg-20260914-compiler-help-v1',
                       'qeq-resident-pcg-20260914-'+remote_name)
    query=replace_once(query,"cmd=['/usr/bin/timeout','--kill-after=5s','90s',str(sdk/'cs_python'),'-B',frontend,'--help']",
        "probe=\"import pathlib,subprocess; p=pathlib.Path(\"+repr(frontend)+\").with_name('cslc-driver'); assert p.is_file(); print('DRIVER_PATH '+str(p),flush=True); raise SystemExit(subprocess.call([str(p),'--help']))\"\n"
        "cmd=['/usr/bin/timeout','--kill-after=5s','90s',str(sdk/'cs_python'),'-B','-c',probe]")
    if hidden: query=replace_once(query,"subprocess.call([str(p),'--help'])","subprocess.call([str(p),'--help-hidden'])")
    query=replace_once(query,"kind='INSTALLED_COMPILER_HELP_ONLY'","kind='INSTALLED_COMPILER_BACKEND_HELP_ONLY'")
    compile(query,'backend-help-query','exec')
    base.REMOTE=query
    base.HERE=Path(__file__).resolve().parent/('backend-hidden-help' if hidden else 'backend-help')
    base.HERE.mkdir(exist_ok=False)
    return base.main()

if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser();ap.add_argument('--hidden',action='store_true')
    raise SystemExit(main(ap.parse_args().hidden))
