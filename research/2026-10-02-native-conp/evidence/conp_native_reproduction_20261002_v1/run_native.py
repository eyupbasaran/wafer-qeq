"""Run only the new local harness, with explicit deadlines and owned-child bounds."""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import time

ROOT=Path(__file__).resolve().parent
DEADLINE=datetime(2026,10,2,1,16,58,tzinfo=timezone.utc)
ENV=os.environ.copy()
ENV.update(ZIG_GLOBAL_CACHE_DIR=str(ROOT/"toolchain/global-cache"), ZIG_LOCAL_CACHE_DIR=str(ROOT/"toolchain/local-cache"))
NO_WINDOW=getattr(subprocess,"CREATE_NO_WINDOW",0)
records=[]

def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def guard(reserve):
    if (DEADLINE-datetime.now(timezone.utc)).total_seconds()<reserve: raise RuntimeError("Stage deadline reserve failed")
    if shutil.disk_usage(ROOT).free<8*1024**3: raise RuntimeError("Local disk floor failed")

def child(name,args,limit):
    guard(limit+120)
    out=ROOT/(name+".stdout"); err=ROOT/(name+".stderr")
    started=datetime.now(timezone.utc).isoformat(); t=time.monotonic()
    with out.open("xb") as stdout, err.open("xb") as stderr:
        p=subprocess.Popen(args,cwd=ROOT,env=ENV,stdout=stdout,stderr=stderr,creationflags=NO_WINDOW)
        try: rc=p.wait(timeout=limit)
        except subprocess.TimeoutExpired:
            subprocess.run(["taskkill","/PID",str(p.pid),"/T","/F"],capture_output=True,timeout=20,creationflags=NO_WINDOW)
            p.wait(timeout=20)
            raise RuntimeError(f"Owned child {name} exceeded bound")
    record={"name":name,"args":list(map(str,args)),"started_utc":started,"elapsed_orchestration_seconds":time.monotonic()-t,
            "exit_code":rc,"stdout_bytes":out.stat().st_size,"stderr_bytes":err.stat().st_size,
            "stdout_sha256":sha(out),"stderr_sha256":sha(err)}
    records.append(record)
    print(json.dumps(record),flush=True)
    if record["stdout_bytes"]+record["stderr_bytes"]>64*1024**2: raise RuntimeError("Evidence size limit exceeded")
    if rc: raise RuntimeError(f"Child failed: {name}; inspect preserved stderr")

def main():
    zig=ROOT/"toolchain/zig-x86_64-windows-0.16.0/zig.exe"
    assert zig.is_file()
    receipt=ROOT/"execution.json"
    if receipt.exists(): raise RuntimeError("Existing execution record; do not relaunch")
    status="INCOMPLETE"
    try:
        for level in ["0","2"]:
            exe=ROOT/("native-o"+level+".exe")
            if exe.exists(): raise RuntimeError("Existing native executable; inspect before retry")
            child("compile-o"+level,[str(zig),"c++","-std=c++17","-O"+level,"-fno-fast-math","-ffp-contract=off",str(ROOT/"harness.cpp"),"-o",str(exe)],600)
            child("native-o"+level,[str(exe),str(ROOT/"fixtures.txt")],30)
            records[-1]["executable_sha256"]=sha(exe)
        status="COMPLETED_NATIVE_SLICE_NOT_SOLVER"
    finally:
        with receipt.open("x",encoding="utf-8") as f:
            json.dump({"status":status,"recorded_utc":datetime.now(timezone.utc).isoformat(),"runs":records,
                       "is_performance_benchmark":False,"is_native_lammps_solver_run":False},f,indent=2)

if __name__=="__main__": main()
