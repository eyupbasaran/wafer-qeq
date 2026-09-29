"""Exactly one bounded full-grid compile; no simulator or scientific entrypoint."""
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
def guard(args, timeout=30):
    return json.loads(subprocess.check_output(GUARD+args,timeout=timeout))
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
    signal.alarm(2700)
    manifest=json.loads((ROOT/"package-manifest.json").read_text())
    result=dict(status="FAIL_PREFLIGHT",compiler_invocations=0,runtime_sessions=0,scientific_entrypoints=0,
                all_real_grid_compile_only=True,shared_host_contaminated=False,known_terminated=True,job=manifest["job"],
                candidate_manifest_sha256=manifest["candidate_manifest_sha256"])
    begun=False;begin_attempted=False;monitor=None
    try:
        require(os.getuid()==1000 and Path("/sys/devices/virtual/dmi/id/board_asset_tag").read_text().strip()=="i-05427334d0e0bf830","Expected existing AWS machine")
        require(str(ROOT)==manifest["namespace"] and ROOT.name.startswith("qeq-checkpoint-trace2-full-"),"Exact fresh namespace")
        require(manifest["compile_seconds"]==2400 and manifest["runtime_sessions"]==0,"Compile-only scope")
        require(sha(Path(GUARD[-1]))=="bff325b489fb89b08be88da4b1449e1fc4e8952556f77cfa5fcff39e49d7dc83","Installed guard identity")
        state=guard(["--dry-run","status"])
        require(all(v["phase"]=="received" for v in state["state"]["jobs"].values()),"Existing job/results still pending")
        for rel,pin in manifest["files"].items():
            f=ROOT/rel
            require(f.is_file() and not f.is_symlink() and f.resolve().is_relative_to(ROOT),"Regular packaged path")
            require(f.stat().st_size==pin["bytes"] and sha(f)==pin["sha256"],"Packaged byte identity: "+rel)
        candidate=json.loads((ROOT/"candidate-manifest.json").read_text())
        require(sha(ROOT/"candidate-manifest.json")==manifest["candidate_manifest_sha256"],"Exact candidate")
        require(candidate["selected_owners"] is None and candidate["stub_grid_must_never_run"] is False and len(candidate["tiles"])==1500,"Complete all-real 1500-owner layout")
        require(manifest["candidate_manifest_sha256"]=="6fa932e2aa9ed4fce0a408e1eb2b0442663220ab98204576448ef5a9e0b584ff","Frozen full-v3 candidate")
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
        from host_admission import SharedHostMonitor
        monitor=SharedHostMonitor(ROOT,manifest["job"],guard)
        conflict=monitor.inspect("before",force=True)
        if conflict:
            result.update(status="FAIL_SHARED_HOST_CONFLICT",shared_host_contaminated=True,shared_host_conflict=conflict)
            raise ValueError("Shared-host admission refused")
        begin_attempted=True
        started=guard(["begin",manifest["job"]]);begun=True
        require(started["state"]["jobs"][manifest["job"]]["phase"]=="active" and
                started["state"]["requested"] is False and started["state"]["deadline_uptime"] is None,
                "Registered bounded compile with countdown disarmed")
        require({k:v for k,v in started["state"]["jobs"].items() if k!=manifest["job"]}==state["state"]["jobs"],
                "All other guard jobs unchanged")
        conflict=monitor.inspect("post_begin",force=True)
        if conflict:
            result.update(status="FAIL_SHARED_HOST_CONFLICT",shared_host_contaminated=True,shared_host_conflict=conflict)
            raise ValueError("Shared-host post-begin admission refused")
        import process_support as support
        args=[SDK/"cs_python","-B",FRONTEND,"--arch=wse3","./layout.csl","--params="+",".join(f"{k}:{v}" for k,v in PARAMS.items()),"--fabric-dims=57,32","--fabric-offsets=4,1","-o",ROOT/"build","--memcpy","--channels","1","--width-west-buf=0","--width-east-buf=0","--verbose","--max-parallelism=2"]
        result.update(status="FAIL_COMPILE",compiler_invocations=1,known_terminated=False)
        passed=support.command("compile",args,2400,ROOT/"source",dict(deadline_epoch=time.time()+2520,conflict_probe=monitor.probe))
        status=json.loads((ROOT/"logs/compile.status.json").read_text())
        result.update(status="PASS_COMPILER_EXIT_ONLY_UNQUALIFIED" if passed else "FAIL_COMPILE",
                      compiler_status=status,known_terminated=status["known_terminated"])
        conflict=status.get("shared_host_conflict") or monitor.inspect("after",force=True)
        if conflict:
            result.update(status="FAIL_SHARED_HOST_CONFLICT",shared_host_contaminated=True,shared_host_conflict=conflict)
        for rel,pin in manifest["files"].items():require(sha(ROOT/rel)==pin["sha256"],"Packaged input changed")
    except BaseException as exc:
        if result["status"] != "FAIL_SHARED_HOST_CONFLICT":
            result["status"]="FAIL_POSTCOMPILE_CUSTODY" if result["compiler_invocations"] else "FAIL_PREFLIGHT"
        result["error"]=repr(exc)
    finally:
        if monitor is not None:result["shared_host_monitor"]=monitor.summary()
        finalize_guard(result,manifest["job"],begun,begin_attempted)
        with (ROOT/"operation.json").open("x") as f:json.dump(result,f,indent=2)
        outputs={}
        for rel in ["operation.json"]+[p.relative_to(ROOT).as_posix() for folder in ("build","logs") for p in (ROOT/folder).rglob("*") if p.is_file()]:
            f=ROOT/rel;require(not f.is_symlink(),"Output symlink")
            outputs[rel]=dict(bytes=f.stat().st_size,sha256=sha(f))
        require(len(outputs)<5000 and sum(x["bytes"] for x in outputs.values())<512*1024**2,"Bounded artifact retrieval")
        receipt=dict(schema="sca-full-compile-receipt-v1",job=manifest["job"],namespace=str(ROOT),
                     candidate_manifest_sha256=manifest["candidate_manifest_sha256"],files=outputs)
        (ROOT/"retrieval-manifest.json").write_text(json.dumps(receipt,indent=2))
        with tarfile.open(ROOT/"result.tar.gz","w:gz") as t:
            for rel in list(outputs)+["retrieval-manifest.json"]:t.add(ROOT/rel,arcname=rel,recursive=False)
        print(json.dumps(dict(status=result["status"],job=manifest["job"],known_terminated=result["known_terminated"],
                             receipt_sha256=sha(ROOT/"retrieval-manifest.json"),archive_sha256=sha(ROOT/"result.tar.gz"))),flush=True)
    signal.alarm(0)
    return 0 if result["status"].startswith("PASS_") else 2
if __name__=="__main__":sys.exit(main())

