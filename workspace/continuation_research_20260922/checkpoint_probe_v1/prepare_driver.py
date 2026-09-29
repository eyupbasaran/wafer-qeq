"""Derive the five-readback diagnostic driver and fake-SDK tests, locally only."""
import hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
SCA=Path('C:/Users/eyupa/Documents/ChatGPT/SC Asia/experiments/resident_solver_v1')
PINS={'full_solver_driver.py':'8b1229d12db0835912ce7af3b5b97d99dae0527130e475d54f2c40872c4db32e',
      'test_full_solver_driver.py':'40d23d6d2103d223070cc65c40eb7236a698b44aacc85d3510da70be7f97a8a4',
      'validate_capture.py':'63519bfbf93387b477b9c728755a7da49f413c75225e8a2a55b7ac2f394879d8'}
def need(ok,label):
    if not ok:raise ValueError(label)
def ident(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def once(raw,old,new):
    need(raw.count(old)==1,'Unique driver edit: '+old[:80]);return raw.replace(old,new,1)
def main():
    raw={n:(SCA/n).read_bytes() for n in PINS}
    for name,content in raw.items():need(ident(content)['sha256']==PINS[name],'Frozen driver dependency')
    driver=raw['full_solver_driver.py'].decode()
    edits=[('One resident full-solver SDK session with five terminal symbol readbacks.',
            'One checkpoint/restart diagnostic SDK session with five terminal readbacks.'),
           ("'pilot_vectors': (4, 'u4')","'pilot_vectors': (8, 'u4')"),
           ("'scasia-resident-solver-source-v1'","'qeq-checkpoint-restart-probe-source-v1'"),
           ("manifest['max_h_epochs'] == 401","manifest['max_h_epochs'] == 3"),
           ('at most 200 updates and 401 H epochs, including native checkpoints.',
            'at most three H epochs in the separate one-update checkpoint/restart probe.'),
           ("'Full checkpoint operator contract')",
            "'Three-H checkpoint operator contract')\n    need(manifest['probe_abi'] == 2 and manifest['complete_reason'] == 5 and manifest['not_exercised_reason'] == 1, 'Explicit diagnostic result ABI')")]
    for old,new in edits:driver=once(driver,old,new)
    driver=driver.replace('FAIL_RESIDENT_SOLVER','FAIL_CHECKPOINT_PROBE')
    tests=raw['test_full_solver_driver.py'].decode()
    tests=once(tests,"HERE / 'full_solver_driver.py'","HERE / 'probe_driver.py'")
    tests=once(tests,"HERE / 'validate_capture.py'",repr(str(SCA/'validate_capture.py')))
    tests=tests.replace('FAIL_RESIDENT_SOLVER','FAIL_CHECKPOINT_PROBE')
    files={'probe_driver.py':driver.encode(),'test_probe_driver.py':tests.encode()}
    need(all(not (HERE/n).exists() for n in files),'No-clobber generated driver/test')
    for name,content in files.items():compile(content,name,'exec')
    for name,content in files.items():
        with (HERE/name).open('xb') as f:f.write(content)
    with (HERE/'driver-lineage.json').open('x') as f:
        json.dump(dict(parents=PINS,edits=edits,five_full_array_readbacks=True,
                       native_execution=False,outputs={n:ident(r) for n,r in files.items()}),f,indent=2)
    print(json.dumps(dict(status='PASS_PROBE_DRIVER_DERIVATION_ONLY',outputs={n:ident(r) for n,r in files.items()})))
if __name__=='__main__':main()
