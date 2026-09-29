"""Saved-only independent native192 arithmetic audit; never invokes SDK/solver.

Revision 3: generated auxiliary fields are inventoried without loader-semantic assumptions.
Package/retrieval custody and complete capture order precede arithmetic replay.
Pure protocol validation is deliberately reused from the pinned production
driver; binary32 stage replay, coordinate decoding and clocks are independent.
Run under the parent's 120-second whole-child CPU/wall watchdog.
"""
import os
for _name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_name] = "1"
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

import argparse
import hashlib
import importlib.util
import json
from pathlib import Path, PurePosixPath
import sys
import tarfile
import time

import numpy as np

HERE = Path(__file__).resolve().parent
ORACLE_SHA = "9ff00ce1a579dd4d09ebfd26f9091499b21e527e83f3f6b4d65f4b1615f86574"
REPLAY_SHA = "25ec05ff364c6d5a34533bf866ccda5efd915c3b90665700522cb4d51b8e1f57"
GENERATED_INVENTORY_SHA = "5e367b0ead9d4a6afe9a869fc04c2dc41ff683d6395252238fbc4b4ceba8c5a4"
SEQUENCE = ((1,0,0,"s"),(2,1,0,"s"),(3,1,1,"s"),(4,1,0,"t"),(5,1,1,"t"),
            (6,1,0,"q"),(7,1,1,"q"),(8,1,0,"q"),(9,1,1,"q"),(10,0,0,"s"))
REMOTE = "/home/ubuntu/qeq-native192-compensated-20260910-v1"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for data in iter(lambda: f.read(1024*1024), b""):
            h.update(data)
    return h.hexdigest()


def identity(path):
    return {"bytes": Path(path).stat().st_size, "sha256": sha(path)}


def json_file(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def safe_path(root, name):
    require(isinstance(name,str) and name and "\\" not in name and ":" not in name, "portable relative path")
    p = PurePosixPath(name)
    require(not p.is_absolute() and ".." not in p.parts and p.as_posix() == name, "canonical relative path")
    root = Path(root).resolve()
    result = root.joinpath(*p.parts)
    require(result.resolve().is_relative_to(root) and not result.is_symlink(), "path remains within evidence")
    return result


def archive_identity(path, expected):
    """No extraction; hash every regular member with exact expected closure."""
    seen = set()
    with tarfile.open(path,"r:gz") as archive:
        for member in archive:
            safe_path(Path.cwd(),member.name)
            require(member.isfile() and member.name not in seen and member.name in expected, "regular unique archive member")
            seen.add(member.name)
            h = hashlib.sha256(); size = 0
            stream = archive.extractfile(member)
            for data in iter(lambda: stream.read(1024*1024),b""):
                h.update(data);size += len(data)
            require(expected[member.name] == {"bytes":size,"sha256":h.hexdigest()}, "archive member identity: "+member.name)
    require(seen == set(expected),"complete archive member closure")


def load_module(path, pin, name):
    require(sha(path)==pin,"reviewed module hash: "+name)
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module
    spec.loader.exec_module(module)
    return module


def protocol(driver):
    require(tuple(driver.SEQUENCE)==SEQUENCE,"fixed ten calls")
    operations=[];records=[]
    def upload(name):operations.append(dict(operation="h2d",symbol=name,status="completed"))
    def download(label,name,extent,kind):
        operations.append(dict(operation="d2h",symbol=name,label=label,status="completed"))
        records.append((label,name,extent,kind))
    for name in driver.MATRIX:upload(name)
    for name in driver.base.ECHO_ORDER:
        extent,kind=driver.MATRIX[name];download("initial-"+name,name,extent,kind)
    upload("y_local_buf");download("initial-y","y_local_buf",3,"f4")
    for epoch,work,mode,label in SEQUENCE:
        prefix=f"epoch-{epoch:02d}"
        upload("run_config");upload("row_input_bits")
        download(prefix+"-config-before","run_config",3,"u4")
        download(prefix+"-input-before","row_input_bits",3,"u4")
        operations.append(dict(operation="launch",symbol="start",status="completed"))
        for name,(extent,kind) in driver.SPEC.items():download(prefix+"-"+name,name,extent,kind)
        download(prefix+"-input-after","row_input_bits",3,"u4")
        download(prefix+"-config-after","run_config",3,"u4")
    for name,(extent,kind) in driver.MATRIX.items():download("final-"+name,name,extent,kind)
    return operations,records


def clock48(words):
    require(words.shape==(3,) and words.dtype==np.dtype("u4") and np.all(words<=65535),"three timestamp words")
    return sum(int(word) << (16*i) for i,word in enumerate(words))


def read_capture(output, arrays, metadata, driver, replay):
    capture=json_file(output/"capture.json")
    operations,records=protocol(driver)
    require(capture["error"] is None and capture["stop_error"] is None,"completed clean SDK session")
    require(capture["operations"]==operations,"complete ordered SDK operation receipts")
    require(len(capture["records"])==len(records) and len(capture["calls"])==10,"complete raw/call counts")
    raw={};words=0;closure={"capture.json","result.json"}
    upper16=[]
    for record,(label,name,extent,kind) in zip(capture["records"],records):
        file="raw/"+label+".npz";closure.add(file)
        require(record["label"]==label and record["symbol"]==name and record["file"]==file and record["complete"] is True,"ordered complete raw record")
        path=safe_path(output,file)
        require(identity(path)=={k:record[k] for k in ("bytes","sha256")},"raw capture identity")
        with np.load(path,allow_pickle=False) as z:
            require(z.files==[name],"one raw field per NPZ")
            a=z[name].copy()
        expected_dtype=np.dtype("u4" if kind=="u2" else kind)
        require(a.shape==(8,8,extent) and a.dtype==expected_dtype,"all64PE raw array ABI")
        require(record["shape"]==list(a.shape) and record["dtype"]==a.dtype.str,"raw inventory shape/dtype")
        target=None
        if name in driver.MATRIX:target=arrays["input_"+name]
        elif label=="initial-y":target=np.full((8,8,3),-12345.25,dtype="f4")
        elif name in ("run_config","row_input_bits"):
            epoch=int(label.split("-")[1]);_,work,mode,vector=SEQUENCE[epoch-1]
            target=(np.broadcast_to(np.array([epoch,work,mode],dtype="u4"),(8,8,3)) if name=="run_config"
                    else arrays["global_rhs_bits"][:,("s","t","q").index(vector)].reshape(8,8,3))
        if target is not None:
            if kind=="u2":
                require(np.array_equal(a&65535,target.astype("u4")),"16bit matrix echo")
                upper16.append({"label":label,"nonzero_upper16":int(np.count_nonzero(a>>16))})
            else:require(np.array_equal(a.view("u4"),target.view("u4")),"exact32 input/sentinel echo")
        raw[label]=a;words+=a.size
    coords={}
    for row,col,bits in zip(arrays["source_rows"],arrays["source_columns"],arrays["source_value_bits"]):
        key=int(row),int(col)
        require(key not in coords,"unique qualified source coordinates")
        coords[key]=int(bits)
    require(len(coords)==7180,"complete qualified principal matrix")
    reports=[];repeats={};prior={}
    for epoch,work,mode,label in SEQUENCE:
        prefix=f"epoch-{epoch:02d}"
        epoch_raw={name:raw[prefix+"-"+name] for name in driver.SPEC}
        # Reuse only the explicitly disclosed pure protocol validator.
        protocol_report=driver.validate_epoch(epoch_raw,arrays,epoch,work,mode,label)
        saved=json_file(output/(prefix+"-validation.json"));closure.add(prefix+"-validation.json")
        require(saved==capture["calls"][epoch-1]==protocol_report,"stored/pure protocol verdict agreement")
        clocks=epoch_raw["time_words"]
        require(not np.any(clocks[:7]) and not np.any(clocks[7,:7]),"root-only clocks")
        start,end=clock48(clocks[7,7,:3]),clock48(clocks[7,7,3:])
        require(0<start<end<2**48 and (start,end,end-start)==(saved["start"],saved["end"],saved["cycles"]),"independent same-root cycles")
        row={"epoch":epoch,"work":work,"arithmetic":mode,"input":label,"start":start,"end":end,"cycles":end-start}
        if work:
            result=replay.replay_native(arrays,arrays["global_rhs_bits"][:,("s","t","q").index(label)],epoch_raw,
                                        metadata["geometry"],metadata["capacities"],mode,coords)
            require(result["max_absolute_error"]==saved["accuracy"]["max_absolute_error"] and
                    result["max_error_over_abs_product_sum"]==saved["accuracy"]["max_error_over_abs_product_sum"],"independent exact error summary")
            row["arithmetic_replay"]=result
            key=label,mode;bits=epoch_raw["y_local_buf"].view("u4")
            if key in prior:
                differences=int(np.count_nonzero(bits!=prior[key]))
                repeats[f"{label}-mode{mode}"]=differences
                require(differences==0,"same-mode repeated charge output bits")
            else:prior[key]=bits.copy()
        else:row["arithmetic_replay"]=None
        reports.append(row)
    require(set(repeats)=={"q-mode0","q-mode1"},"both repeated charge arms checked")
    require({p.relative_to(output).as_posix() for p in output.rglob("*") if p.is_file()}==closure,"exact runtime output closure")
    result=json_file(output/"result.json")
    require(result["status"]=="PASS_NATIVE_COMPENSATED_PROTOCOL_TEN_EPOCHS" and result["epochs"]==capture["calls"],"completed runtime result")
    for key,value in {"raw_record_count":len(records),"entrypoint_calls":10,"scalar_calls":8,"output_scalars":1536}.items():
        require(result[key]==value,"runtime count "+key)
    require(result["independent_stage_replay_required"] is True and result["no_solver_quality_or_speedup_claim"] is True,"runtime scope")
    return {"epochs":reports,"raw_records":len(records),"raw_words":words,"operations":len(operations),
            "repeat_bit_differences":repeats,"native16_upper_bits":upper16}


def audit(args):
    evidence=args.evidence.resolve();launch=args.launch.resolve()
    require(sha(args.package)==args.package_sha256,"parent frozen package identity")
    package_manifest=json_file(evidence/"package_manifest.json")
    members=package_manifest["files"]
    archive_identity(args.package,{**members,"package_manifest.json":identity(evidence/"package_manifest.json")})
    for name,entry in members.items():require(identity(safe_path(evidence,name))==entry,"packaged returned input "+name)
    require(members["fixture.json"]["sha256"]==args.fixture_sha256 and members["simulator_driver.py"]["sha256"]==args.driver_sha256,"reviewed input/module pins")
    require(sha(evidence/"retrieval_manifest.json")==args.retrieval_sha256,"parent retrieval manifest pin")
    retrieval=json_file(evidence/"retrieval_manifest.json")
    for name,entry in retrieval.items():require(identity(safe_path(evidence,name))==entry,"retrieved identity "+name)
    require({p.relative_to(evidence).as_posix() for p in evidence.rglob("*") if p.is_file()}==set(retrieval)|{"retrieval_manifest.json"},"retrieved file closure")
    archive_identity(launch/"returned.tar.gz",{**retrieval,"retrieval_manifest.json":identity(evidence/"retrieval_manifest.json")})
    intent=json_file(launch/"intent.json");launch_status=json_file(launch/"status.json")
    require(intent["package_identity"]==identity(args.package) and intent["retry"] is False and
            intent["command"].count("ssh")==1 and "ConnectionAttempts=1" in intent["command"],"one transport frozen intent")
    require(launch_status["returncode"]==0 and launch_status["timeout"] is False,"completed transport")
    operation=json_file(evidence/"operation.json")
    require(operation=={"status":"PASS_NATIVE_COMPENSATED_PROTOCOL_TEN_EPOCHS","compile_invocations":1,
                        "runtime_sessions_requested":1,"independent_stage_replay_required":True},"one successful compiler/session")
    require(json_file(evidence/"bootstrap-runner-status.json")=={"outer_timeout":False,"forced_kill":False,"returncode":0},"clean bootstrap runner")
    for label in ("compile","runtime"):
        rec=json_file(evidence/f"logs/{label}.status.json")
        require(rec["returncode"]==0 and not any(rec[k] for k in ("timeout","trace_limit_exceeded","simlog_limit_exceeded","owned_descendants_after_exit")),"clean "+label+" completion")
        require(all(rec[k] is None for k in ("monitor_error","termination_error","trace_inventory_error")),"clean process monitoring")
        if label=="runtime":
            expected=["-B",REMOTE+"/simulator_driver.py","--build",REMOTE+"/build","--fixture",REMOTE+"/fixture.json","--arrays",REMOTE+"/arrays.npz","--fixture-sha256",args.fixture_sha256,"--output",REMOTE+"/runtime-output"]
            require(len(rec["args"])==13 and rec["args"][0].endswith("/cs_python") and rec["args"][1:]==expected,"runtime executable/input/output bindings")
    trace=json_file(evidence/"trace-state.json")
    require(trace["files"]==[] and trace["total_bytes"]==0,"trace suppression")
    # Pinned local pure driver must equal the returned packaged driver. No SDK entrypoint is called.
    require(sha(args.driver)==args.driver_sha256,"local reviewed driver")
    sys.path.insert(0,str(args.driver.resolve().parent))
    driver=load_module(args.driver,args.driver_sha256,"saved_protocol_driver")
    load_module(HERE/"neumaier_oracle.py",ORACLE_SHA,"neumaier_oracle")
    replay=load_module(HERE/"replay_native.py",REPLAY_SHA,"independent_native_replay")
    metadata,arrays=driver.load_fixture(evidence/"fixture.json",evidence/"arrays.npz",args.fixture_sha256)
    for name in ("source_rows","source_columns","source_value_bits"):
        require(arrays[name].shape==(7180,) and arrays[name].dtype==np.dtype("u4"),"canonical source coordinate ABI")
    # V3: recheck every recorded pre-runtime image with the unchanged parser.
    # Exactly three runtime-generated auxiliaries receive a separate inventory,
    # never a compute SRAM/placement claim. No arithmetic path is changed.
    elf=load_module(evidence/"elf_gate.py",members["elf_gate.py"]["sha256"],"saved_elf_parser")
    generated=load_module(HERE/"generated_elf_inventory_v2.py",GENERATED_INVENTORY_SHA,"saved_generated_inventory")
    recorded=json_file(evidence/"memory.json")
    memory=generated.recheck(evidence/"build",recorded,driver.PARAMS,elf,expected_recorded_count=78)
    capture=read_capture(evidence/"runtime-output",arrays,metadata,driver,replay)
    for name,entry in retrieval.items():require(identity(safe_path(evidence,name))==entry,"retrieved identity after replay "+name)
    return {"status":"PASS_INDEPENDENT_NATIVE192_COMPENSATED_ACTUAL","package_sha256":args.package_sha256,
            "retrieval_sha256":args.retrieval_sha256,"fixture_sha256":args.fixture_sha256,
            "driver_sha256":args.driver_sha256,"retrieved_files":len(retrieval),"capture":capture,
            "memory":{"status":memory["status"],"stored_images":memory["stored_all_images"],
                      "max_static_end":memory["max_low_memory_end"],"limitations":memory["limitations"],
                      "total_postruntime_elf_files":memory["total_postruntime_elf_files"],
                      "generated_auxiliaries":memory["generated_auxiliaries"]},
            "audit_revision":3,"generated_inventory_sha256":GENERATED_INVENTORY_SHA,
            "pure_driver_protocol_validator_reused":True,"sdk_or_solver_invoked":False,
            "claims":["All64PE arithmetic readbacks, eight scalar products, fixed ten calls.",
                      "Instrumented same-root READY-to-DONE intervals include transpose and observation.",
                      "No assumption that compensated outputs improve accuracy, no inherited gamma34 gate.",
                      "No full QEq, solver speedup, physical hardware or chemistry-accuracy claim."]}


def main():
    start=time.perf_counter();cpu=time.process_time()
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("evidence","launch","package","driver","output"):p.add_argument("--"+key,type=Path,required=True)
    for key in ("package","retrieval","fixture","driver"):p.add_argument("--"+key+"-sha256",required=True)
    a=p.parse_args();a.output.mkdir(parents=False,exist_ok=False)
    result={"status":"FAIL_INDEPENDENT_NATIVE192_COMPENSATED_ACTUAL"}
    try:result=audit(a)
    except Exception as exc:result["error"]=repr(exc)
    result["resources"]={"wall_seconds":time.perf_counter()-start,"process_cpu_seconds":time.process_time()-cpu,
                         "parent_whole_child_watchdog_seconds":120}
    result["audit_source_sha256"]=sha(__file__)
    result["arithmetic_helper_sha256"]={"oracle":ORACLE_SHA,"replay":REPLAY_SHA}
    if max(result["resources"]["wall_seconds"],result["resources"]["process_cpu_seconds"])>120:
        result["status"]="FAIL_AUDIT_RESOURCE_BOUND"
    with (a.output/"result.json").open("x",encoding="utf-8") as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps({k:v for k,v in result.items() if k not in ("capture",)},indent=2))
    return 0 if result["status"]=="PASS_INDEPENDENT_NATIVE192_COMPENSATED_ACTUAL" else 2


if __name__=="__main__":
    raise SystemExit(main())




