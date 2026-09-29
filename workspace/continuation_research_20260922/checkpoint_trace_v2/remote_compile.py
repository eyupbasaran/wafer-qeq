"""Exactly one bounded selected-owner compile. Never runs the stub grid."""
import hashlib, json, os, shutil, signal, subprocess, sys, tarfile, time
from pathlib import Path
ROOT=Path(__file__).resolve().parent
SDK=Path("/home/ubuntu/software/cerebras/sdk/cs_sdk")
IMAGE=SDK/"sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif"
GUARD=["sudo","-n","/usr/bin/python3","/opt/waferqeq-vm-guard/v1/guard.py"]
PARAMS=dict(nrows=3000,ncols=3000,pcols=50,prows=30,max_local_nnz=953,max_local_nnz_cols=60,max_local_nnz_rows=100,local_vec_sz=2,local_out_vec_sz=2,y_pad_start_row_idx=100)
FRONTEND="/cb/toolchains/cslang/rel-sdk-2.10.0/202604012315-1813-1394a6ea/bin/cslc"
def sha(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda:f.read(4*1024**2),b""):h.update(chunk)
    return h.hexdigest()
def require(ok,msg):
    if not ok:raise ValueError(msg)
def guard(args):
    return json.loads(subprocess.check_output(GUARD+args,timeout=30))
def interrupted(signum, frame):
    raise RuntimeError("Bounded compiler runner interrupted: "+str(signum))

def finalize_guard(result, job, begun, begin_attempted):
    """Preserve scientific/process outcome even if guard transport fails."""
    result["guard_completion_confirmed"] = False
    result["guard_unresolved"] = bool(begin_attempted)
    result["guard_phase"] = "not_started" if not begin_attempted else "unknown"
    if not begun:
        if begin_attempted:
            result["guard_error"] = "Begin was attempted but its state transition is unconfirmed; no automatic retry."
        return
    if not result["known_terminated"]:
        result["status"] = "FAIL_PROCESS_CUSTODY"
        result["guard_error"] = "Compiler termination unknown; job is not marked finished."
        return
    try:
        ended = guard(["finish", job, "--exit-code", "0" if result["status"].startswith("PASS_") else "2"])
        phase = ended["state"]["jobs"][job]["phase"]
        require(phase == "awaiting_results", "Guard did not enter awaiting_results")
        require(ended["state"]["requested"] is False and ended["state"]["deadline_uptime"] is None,
                "Finished job cannot arm a shutdown countdown before retrieval")
        result.update(guard_phase=phase, guard_completion_confirmed=True, guard_unresolved=False)
    except BaseException as exc:
        result["status"] = "FAIL_GUARD_FINISH"
        result["guard_error"] = repr(exc)
        # The transition may or may not have committed. Record uncertainty;
        # still write operation.json and return available files below.

def main():
    for sig in (signal.SIGTERM, signal.SIGHUP, signal.SIGALRM):signal.signal(sig, interrupted)
    signal.alarm(480)
    manifest=json.loads((ROOT/"package-manifest.json").read_text())
    result=dict(status="FAIL_PREFLIGHT",compiler_invocations=0,runtime_sessions=0,scientific_entrypoints=0,
                selected_stub_grid_never_run=True,known_terminated=True,job=manifest["job"],
                candidate_manifest_sha256=manifest["candidate_manifest_sha256"])
    begun=False;begin_attempted=False
    try:
        require(os.getuid()==1000 and Path("/sys/devices/virtual/dmi/id/board_asset_tag").read_text().strip()=="i-05427334d0e0bf830","Expected existing AWS machine")
        require(str(ROOT)==manifest["namespace"] and ROOT.name.startswith("qeq-checkpoint-trace2-selected-"),"Exact fresh namespace")
        require(manifest["compile_seconds"]==240 and manifest["runtime_sessions"]==0,"Compile-only scope")
        require(sha(Path(GUARD[-1]))=="bff325b489fb89b08be88da4b1449e1fc4e8952556f77cfa5fcff39e49d7dc83","Installed guard identity")
        state=guard(["--dry-run","status"])
        require(all(v["phase"]=="received" for v in state["state"]["jobs"].values()),"Existing job/results still pending")
        # Existing compiler/simulator descendants must be absent. Python orchestration itself is not a scientific process.
        for f in Path("/proc").glob("[0-9]*/comm"):
            try:name=f.read_text().strip().lower()
            except FileNotFoundError:continue
            require(not any(k in name for k in ("cslc","ld.lld","simfab","simulator","apptainer","singularity")),"Another compiler/simulator exists")
        for rel,pin in manifest["files"].items():
            f=ROOT/rel
            require(f.is_file() and not f.is_symlink() and f.resolve().is_relative_to(ROOT),"Regular packaged path")
            require(f.stat().st_size==pin["bytes"] and sha(f)==pin["sha256"],"Packaged byte identity: "+rel)
        candidate=json.loads((ROOT/"candidate-manifest.json").read_text())
        require(sha(ROOT/"candidate-manifest.json")==manifest["candidate_manifest_sha256"],"Exact candidate")
        require(candidate["selected_owners"]==[0,49,51,621,775,1249,1450,1499] and candidate["stub_grid_must_never_run"] is True,"Selected non-runnable layout")
        require(candidate["params"]==PARAMS and candidate["static_limit_bytes"]==48128,"Geometry and reserve")
        source_files={p.relative_to(ROOT/"source").as_posix():p for p in (ROOT/"source").rglob("*") if p.is_file()}
        require(set(source_files)==set(candidate["sources"]),"Closed source inventory")
        for rel,p in source_files.items():
            require(sha(p)==candidate["sources"][rel]["sha256"],"Candidate source binding")
        require(sha(IMAGE)=="4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a","Pinned SDK image")
        require(sha(SDK/"cs_python")=="62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6","Pinned SDK helper")
        require(shutil.disk_usage(ROOT).free>=3*1024**3,"Disk headroom")
        memory=next(int(s.split()[1])*1024 for s in Path("/proc/meminfo").read_text().splitlines() if s.startswith("MemAvailable:"))
        require(memory>=4*1024**3,"Memory headroom")
        (ROOT/"logs").mkdir();(ROOT/"tmp").mkdir()
        os.environ.update(TMPDIR=str(ROOT/"tmp"),APPTAINER_BINDPATH=f"{ROOT}:{ROOT}",SINGULARITY_BINDPATH=f"{ROOT}:{ROOT}",PYTHONDONTWRITEBYTECODE="1",OPENBLAS_NUM_THREADS="1",OMP_NUM_THREADS="1",PATH=str(SDK)+os.pathsep+os.environ["PATH"])
        begin_attempted=True
        started=guard(["begin",manifest["job"]]);begun=True
        require(started["state"]["jobs"][manifest["job"]]["phase"]=="active" and
                started["state"]["requested"] is False and started["state"]["deadline_uptime"] is None,
                "Registered bounded compile with countdown disarmed")
        require({k:v for k,v in started["state"]["jobs"].items() if k!=manifest["job"]}==state["state"]["jobs"],
                "All other guard jobs unchanged")
        import process_support as support
        args=[SDK/"cs_python","-B",FRONTEND,"--arch=wse3","./layout.csl","--params="+",".join(f"{k}:{v}" for k,v in PARAMS.items()),"--fabric-dims=57,32","--fabric-offsets=4,1","-o",ROOT/"build","--memcpy","--channels","1","--width-west-buf=0","--width-east-buf=0","--verbose","--max-parallelism=2"]
        result.update(status="FAIL_COMPILE",compiler_invocations=1,known_terminated=False)
        passed=support.command("compile",args,240,ROOT/"source",dict(deadline_epoch=time.time()+360))
        status=json.loads((ROOT/"logs/compile.status.json").read_text())
        result.update(status="PASS_COMPILER_EXIT_ONLY_UNQUALIFIED" if passed else "FAIL_COMPILE",
                      compiler_status=status,known_terminated=status["known_terminated"])
        for rel,pin in manifest["files"].items():require(sha(ROOT/rel)==pin["sha256"],"Packaged input changed")
    except BaseException as exc:
        result["status"]="FAIL_POSTCOMPILE_CUSTODY" if result["compiler_invocations"] else "FAIL_PREFLIGHT"
        result["error"]=repr(exc)
    finally:
        finalize_guard(result,manifest["job"],begun,begin_attempted)
        with (ROOT/"operation.json").open("x") as f:json.dump(result,f,indent=2)
        outputs={}
        for rel in ["operation.json"]+[p.relative_to(ROOT).as_posix() for folder in ("build","logs") for p in (ROOT/folder).rglob("*") if p.is_file()]:
            f=ROOT/rel;require(not f.is_symlink(),"Output symlink")
            outputs[rel]=dict(bytes=f.stat().st_size,sha256=sha(f))
        require(len(outputs)<5000 and sum(x["bytes"] for x in outputs.values())<512*1024**2,"Bounded artifact retrieval")
        receipt=dict(schema="sca-selected-compile-receipt-v1",job=manifest["job"],namespace=str(ROOT),
                     candidate_manifest_sha256=manifest["candidate_manifest_sha256"],files=outputs)
        (ROOT/"retrieval-manifest.json").write_text(json.dumps(receipt,indent=2))
        with tarfile.open(ROOT/"result.tar.gz","w:gz") as t:
            for rel in list(outputs)+["retrieval-manifest.json"]:t.add(ROOT/rel,arcname=rel,recursive=False)
        print(json.dumps(dict(status=result["status"],job=manifest["job"],known_terminated=result["known_terminated"],
                             receipt_sha256=sha(ROOT/"retrieval-manifest.json"),archive_sha256=sha(ROOT/"result.tar.gz"))),flush=True)
    signal.alarm(0)
    return 0 if result["status"].startswith("PASS_") else 2
if __name__=="__main__":sys.exit(main())

