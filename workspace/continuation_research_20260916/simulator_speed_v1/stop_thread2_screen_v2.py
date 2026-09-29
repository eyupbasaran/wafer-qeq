"""Separate reviewed stop after read-only inspection of Apptainer's process tree.

v1 failed at its leader-argv assertion before any signal. Apptainer rewrites
the parent argv/cwd; the actual driver is a grandchild in the recorded group.
No experiment is restarted. Match the observed group and start identities.
"""
from pathlib import Path

HERE=Path(__file__).resolve().parent
source=(HERE/'stop_thread2_screen.py').read_text()
before="""    cmd=P('/proc',str(pid),'cmdline').read_bytes().split(bytes([0]))
    assert str(root/'simulator_driver.py').encode() in cmd and str(root/'build').encode() in cmd
    assert P('/proc',str(pid),'cwd').resolve()==root
"""
after="""    assert pid==7165 and owner['start_ticks']==2455397
    expected={7165:(7164,2455397),7187:(7165,2455400),7215:(7187,2455405)}
    observed={}
    for proc in P('/proc').iterdir():
        if not proc.name.isdecimal():continue
        try:
            row=(proc/'stat').read_text();f=row[row.rfind(')')+2:].split()
        except FileNotFoundError:continue
        if int(f[2])==pid and f[0]!='Z':
            assert int(f[3])==pid
            observed[int(proc.name)]=(int(f[1]),int(f[19]))
    assert observed==expected
    leader=P('/proc',str(pid),'cmdline').read_bytes().split(bytes([0]))
    assert leader[0]==b'Apptainer runtime parent: sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif'
    cmd=P('/proc/7215/cmdline').read_bytes().split(bytes([0]))
    assert cmd==[b'/python/python-x86_64/bin/python',b'-B',str(root/'simulator_driver.py').encode(),
        b'--build',str(root/'build').encode(),b'--input',str(root/'input/arrays.npz').encode(),
        b'--output',str(root/'output').encode(),b'']
    assert P('/proc/7215/cwd').resolve()==root
"""
assert source.count(before)==1
assert source.count("out=HERE/'thread2-operator-stop-v1'")==1
source=source.replace(before,after,1).replace("out=HERE/'thread2-operator-stop-v1'","out=HERE/'thread2-operator-stop-v2'",1)
compile(source,'reviewed-container-process-stop','exec')
if __name__=='__main__':exec(compile(source,'reviewed-container-process-stop','exec'),dict(__file__=__file__,__name__='__main__'))
