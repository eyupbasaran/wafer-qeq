"""Additive exact-Apptainer-ancestry stop adapter; one manual transport, no retry."""
import hashlib,importlib.util
from pathlib import Path
HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'strict_full_progress_early_stop_v1/stop_owned.py'
PARENT_SHA='62b369439ededc811e6c6b839b588be3c975190313ce80cc003e6ad52b3524ab'

OLD="""    command=read(Path('/proc')/str(runtime['pid'])/'cmdline',16384).replace(b'\\x00',b' ').decode()
    need(str(root/'simulator_driver.py') in command,'Exact intended SDK driver, not another job')
"""

# Filled with actual read-only observed identities, never broad command matching.
PARENT_COMMAND='Apptainer runtime parent: sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif '

def validate_identity(observed,expected):
    if {k:observed.get(k) for k in expected}!=expected:raise ValueError('Exact observed process identity')

def replacement(appinit_command,driver_command,driver_cwd):
    if not isinstance(appinit_command,str) or not appinit_command or not isinstance(driver_command,str):raise ValueError('Exact observed commands')
    namespace='/home/ubuntu/qeq-row-owned1d-strict-full-progress-20260923-runtime-v1'
    if namespace+'/simulator_driver.py' not in driver_command or driver_cwd!=namespace:raise ValueError('Exact driver namespace/cwd')
    records=[dict(pid=23266,ppid=23265,pgid=23266,sid=23266,start_ticks=7095667),
        dict(pid=23289,ppid=23266,pgid=23266,sid=23266,start_ticks=7095670),
        dict(pid=23316,ppid=23289,pgid=23266,sid=23266,start_ticks=7095675)]
    commands=[PARENT_COMMAND,appinit_command,driver_command]
    return '''    def exact_observed_tree():
        expected='''+repr(records)+'''
        commands='''+repr(commands)+'''
        need(runtime['pid']==23266 and runtime['pgid']==23266 and runtime['start_ticks']==7095667,'Exact retained runtime owner')
        for want,command in zip(expected,commands):
            observed=proc(want['pid'])
            need({k:observed[k] for k in want}==want and observed['state']!='Z','Exact live observed process ancestry')
            actual=read(Path('/proc')/str(want['pid'])/'cmdline',16384).replace(b'\\x00',b' ').decode()
            need((actual.strip()==command if want['pid']==23289 else actual==command),'Exact observed command (appinit padding ignored)')
            expected_cwd='/' if want['pid']==23266 else '''+repr(driver_cwd)+'''
            need(os.readlink('/proc/'+str(want['pid'])+'/cwd')==expected_cwd,'Exact observed working namespace')
    exact_observed_tree()
'''

def adapted(appinit_command,driver_command,driver_cwd):
    raw=PARENT.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=PARENT_SHA:raise ValueError('Pinned preserved v1 source')
    spec=importlib.util.spec_from_file_location('preserved_early_stop_v1',PARENT);m=importlib.util.module_from_spec(spec)
    exec(compile(raw,str(PARENT),'exec'),m.__dict__)
    if m.REMOTE.count(OLD)!=1:raise ValueError('Exact replaced identity block')
    remote=m.REMOTE.replace(OLD,replacement(appinit_command,driver_command,driver_cwd))
    anchor="    stopped=support.terminate_group(runtime['pgid'])"
    if remote.count(anchor)!=1:raise ValueError('Exact signal boundary')
    remote=remote.replace(anchor,'    exact_observed_tree() # Revalidate immediately before signalling only the owned SDK group.\n'+anchor)
    compile(remote,'early-stop-v2-remote','exec');m.HERE=HERE;m.REMOTE=remote
    return m

def main():
    # This file is deliberately nonoperational until actual observation is bound.
    from observation import APPINIT_COMMAND,DRIVER_COMMAND,DRIVER_CWD
    return adapted(APPINIT_COMMAND,DRIVER_COMMAND,DRIVER_CWD).main()
if __name__=='__main__':raise SystemExit(main())
