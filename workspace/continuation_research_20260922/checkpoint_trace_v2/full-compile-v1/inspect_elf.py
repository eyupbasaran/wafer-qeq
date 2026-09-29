"""Read-only changed-ABI ELF static gate. No runtime/SDK/compiler invocation."""
import argparse, hashlib, importlib.util, json, re, sys, types
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
SOURCE_ROOT=Path(r"C:\Users\eyupa\Documents\Cerebras 2")
GRID=SOURCE_ROOT/"continuation_research_20260916/grid_pilot_v1/linked_audit.py"
GRID_SHA="a390eec94f2e39e248d2b81de2489a1e593981e65c4716c2134aa9a2e75384ff"
LIMIT,END=49152,48128
HQ_REQUIRED={"spmv_mod.h_mode":4,"spmv_mod.hq_epoch":4,"spmv_mod.hq_phase":4,
    "spmv_mod.hq_rx_armed":2,"spmv_mod.hq_tx_armed":2,"spmv_mod.hq_packet":804,
    "spmv_mod.arith_left":4,"spmv_mod.arith_right":4,"spmv_mod.arith_result":4,
    "q_column_bits":240,"output_bits":8,"native_status":96}

def need(ok,msg):
    if not ok: raise ValueError(msg)
def ident(raw): return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def read(path):
    path=Path(path);need(path.is_file() and not path.is_symlink(),"Regular file: "+str(path));return path.read_bytes()
def helper():
    raw=read(GRID);need(ident(raw)["sha256"]==GRID_SHA,"Pinned existing ELF foundation")
    spec=importlib.util.spec_from_file_location("scasia_grid_elf_foundation",GRID)
    mod=importlib.util.module_from_spec(spec);exec(compile(raw,str(GRID),"exec"),mod.__dict__);return mod
def derived(fn,**globals_override):
    return types.FunctionType(fn.__code__,dict(fn.__globals__,**globals_override),fn.__name__,fn.__defaults__,fn.__closure__)

def named_zero_backings(data,sections,symbols,legacy,requirements,initializers=None):
    """Require unsplit mutable backings and exact source initializers (zero default)."""
    loads=[p for p in legacy.loads(data) if p[0]==1 and p[3]<LIMIT]
    out={}; initializers=initializers or {}
    for name,size in requirements.items():
        expected=initializers.get(name,bytes(size))
        need(len(expected)==size,"Source initializer extent")
        candidates=[s for s in symbols if s["type"]==1 and legacy.canonical(s["name"])==name]
        unique={(s["address"],s["bytes"],s["section_index"]):s for s in candidates}
        need(len(unique)==1,"Missing/split/ambiguous backing needs review: "+name)
        o=next(iter(unique.values()));start=o["address"];end=start+o["bytes"]
        need(o["bytes"]==size,"Exact backing bytes: "+name)
        need(o["section_flags"]&3==3 and o["section_type"] in (1,8),"Mutable allocated object: "+name)
        need(0<=start<end<=LIMIT,"Backing SRAM bounds: "+name)
        cover=[p for p in loads if p[3]<=start and end<=p[3]+p[6]]
        need(cover,"Backing fully covered by PT_LOAD: "+name)
        actual=bytearray(size)
        assigned=bytearray(size)
        for p in loads:
            need(0<=p[5]<=p[6] and 0<=p[2]<=p[2]+p[5]<=len(data),"Valid PT_LOAD extent")
            # Any PT_LOAD zero-fill tail intersecting this object must agree too;
            # a later zero-fill segment cannot silently overwrite a nonzero scalar.
            zero_lo,zero_hi=max(start,p[3]+p[5]),min(end,p[3]+p[6])
            if zero_lo<zero_hi:
                need(not any(expected[zero_lo-start:zero_hi-start]),"Conflicting zero-fill initializer: "+name)
            lo,hi=max(start,p[3]),min(end,p[3]+p[5])
            if lo<hi:
                payload=data[p[2]+lo-p[3]:p[2]+hi-p[3]]
                need(len(payload)==hi-lo,"File-backed initializer extent: "+name)
                need(payload==expected[lo-start:hi-start],"Exact file-backed initializer: "+name)
                for i,byte in enumerate(payload,lo-start):
                    need(not assigned[i] or actual[i]==byte,"Conflicting load initializers: "+name)
                    assigned[i]=1;actual[i]=byte
        need(bytes(actual)==expected,"Exact initialized/zero-filled backing: "+name)
        if o["section_type"]==1:
            section=sections[o["section_index"]];offset=section["offset"]+start-section["address"]
            need(any(p[3]<=start and end<=p[3]+p[5] and p[2]+start-p[3]==offset for p in cover),
                 "PROGBITS initializer mapping: "+name)
        for other in symbols:
            if other["type"]!=1 or other["section_index"]!=o["section_index"] or legacy.canonical(other["name"])==name:continue
            need(max(start,other["address"])>=min(end,other["address"]+other["bytes"]),"Object overlap: "+name)
        out[name]=dict(o,symbol_aliases=sorted(s["name"] for s in candidates))
    return dict(backings=out,named_backing_bytes=sum(o["bytes"] for o in out.values()),
                optional_state={},pointers={},unknown={},initializers_checked_including_nobits_file_intersections=True)

def inspect(candidate,build):
    import numpy as np
    candidate=Path(candidate);build=Path(build)
    h=helper();raw=read(candidate/"manifest.json");m=json.loads(raw)
    need(m["schema"]=="qeq-checkpoint-progress-trace-source-v2","Explicit new solver source schema")
    need(h.tree(candidate)==dict(m["files"],**{"manifest.json":ident(raw)}),"Closed complete candidate tree")
    need(m["params"]==h.PARAMS and m["static_limit_bytes"]==END and m["reserve_bytes"]==1024,"Unchanged geometry/reserve")
    selected=m["selected_owners"];expected=selected if selected is not None else list(range(1500))
    need(m["real_owner_count"]==len(expected) and m["stub_count"]==1500-len(expected),"Complete owner count")
    need(m["stub_grid_must_never_run"]==(selected is not None),"Explicit selected-grid prohibition")
    matrix_path=candidate/"input/matrix.npz"
    need(ident(read(matrix_path))==m["matrix_archive"],"Exact matrix archive")
    with np.load(matrix_path,allow_pickle=False) as a: arrays={k:a[k].copy() for k in a.files}
    by_payload=h.bind_tiles(m,arrays)
    legacy,init,scanner,gate=h.helpers(h.matrix_spec(m["params"]))
    echo=json.loads(read(build/"out.json"));gate.check_params(echo["params"],m["params"])
    paths=sorted((build/"bin").glob("*.elf"))
    need(len(paths)==1500,"Exactly 1500 stored compute images")
    image_rows=[];stub_rows=[]
    for path in paths:
        data=read(path);sections,symbols=scanner.parse_symbols(data)
        stub_objects=[s for s in symbols if s["type"]==1 and re.fullmatch(r"stub_value_\d+",legacy.canonical(s["name"]))]
        if stub_objects:
            need(selected is not None,"No stub in full build")
            need(not any(legacy.canonical(s["name"]) in h.MATRIX_NAMES or legacy.canonical(s["name"]).startswith("pilot_")
                         for s in symbols if s["type"]==1),"Stub has no partial matrix/solver backing")
            stat=gate.inspect_elf(data,path.name,True)
            stub_rows.append(dict(file=path.name,sha256=ident(data)["sha256"],low_memory_end=stat["low_memory_end"]))
            continue
        initialized=init.initialized_objects(data)
        tile=h.bind_owner(initialized,by_payload,expected);owner=tile["owner"]
        requirements={n:v["bytes"] for n,v in m["abi"]["arrays"].items()}
        names={legacy.canonical(s["name"]) for s in symbols if s["type"]==1}
        # Clock scratch can be dead-stripped on nonroot; all live numerical arrays remain mandatory.
        if owner!=1499:
            for n in list(requirements):
                if n.endswith("_clock") and n not in names: requirements.pop(n)
        requirements.update(HQ_REQUIRED)
        scalar_state=m["abi"]["scalar_state"]
        requirements.update({n:v["bytes"] for n,v in scalar_state.items()})
        initializers={n:v["initial_value"].to_bytes(v["bytes"],"little") for n,v in scalar_state.items()}
        named=named_zero_backings(data,sections,symbols,legacy,requirements,initializers)
        pointers={n for n in names if n.startswith("pilot_") and n.endswith("_ptr")}
        unknown={n for n in names if n.startswith("pilot_") and n not in requirements and n not in pointers}
        need(not unknown,"Unreviewed additional/split pilot backing: "+repr(sorted(unknown)))
        # Legacy image additionally enforces @zeros PROGBITS only. Its geometry/matrix
        # checks see zero-initialized arrays; new exact-initializer proof above owns scalars.
        zero_named=dict(named,backings={n:o for n,o in named["backings"].items() if n not in scalar_state})
        analyze=derived(legacy.image,named_backings=lambda *args:zero_named)
        row=analyze(data,path.name,True,init,scanner,gate)
        row["named"]=named
        row.update(owner=owner,authored_x=tile["x"],authored_y=tile["y"],
            text_bytes=sum(s["bytes"] for s in row["sections"] if s["name"]==".text"),
            data_bytes=sum(s["bytes"] for s in row["sections"] if s["name"]==".data"),
            bss_bytes=sum(s["bytes"] for s in row["sections"] if s["name"]==".bss"),
            bytes_above_reserve=END-row["static_end"])
        image_rows.append(row)
    owners=[r["owner"] for r in image_rows]
    need(len(owners)==len(set(owners))==len(expected) and set(owners)==set(expected),"Every distinct requested owner proved by payload")
    need(len(stub_rows)==m["stub_count"],"Every stub accounted")
    passed=all(r["reserve_pass"] for r in image_rows)
    return dict(status=("PASS_" if passed else "FAIL_")+("SELECTED" if selected is not None else "FULL")+"_SOLVER_STATIC_MEMORY_ONLY",
        candidate_manifest=ident(raw),helper_sha256=GRID_SHA,producer=ident(read(__file__)),
        selected_owners=selected,images=sorted(image_rows,key=lambda r:r["owner"]),stored_compute_images=1500,
        stub_count=len(stub_rows),stub_images=stub_rows,max_static_end=max(r["static_end"] for r in image_rows),
        minimum_headroom=min(r["static_headroom"] for r in image_rows),all_required_reserve_pass=passed,
        static_limit_bytes=END,reserve_bytes=1024,full_grid_static_layout_proven=passed and selected is None,
        full_grid_fit_proven=False,dynamic_stack_proven=False,runtime_fit_proven=False,
        physical_placement_proven=False,remote_receipt_verified=False,numerical_qualification=False,
        compiler_invoked=False,runtime_executed=False,
        limitations=["Selected grid cannot run; no all-owner fit inference from selected pass.",
          "Static SRAM reserve is engineering slack, not a measured stack/spill bound.",
          "Payload validates logical owner identity; physical-placement decoding remains unproven.",
          "Root transport must independently authenticate the compiler receipt and exact build files.",
          "Function exports may be inlined into SDK RPC; missing STT_FUNC does not establish absence.",
          "No measured cycles, complete solve, checkpoint numerical acceptance, or overlap advantage."])

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--candidate",type=Path,required=True);p.add_argument("--build",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True);a=p.parse_args()
    need(a.output.resolve().is_relative_to(HERE.resolve()) and not a.output.exists(),"Fresh output within isolated experiment")
    try: result=inspect(a.candidate,a.build)
    except Exception as exc: result=dict(status="FAIL_SOLVER_STATIC_AUDIT",error=repr(exc),runtime_executed=False,compiler_invoked=False)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    with a.output.open("x",encoding="utf8") as f: json.dump(result,f,indent=2,allow_nan=False);f.write("\n")
    print(json.dumps({k:result[k] for k in ("status","error","max_static_end","minimum_headroom","all_required_reserve_pass") if k in result},indent=2))
    return 0 if result["status"].startswith("PASS_") else 2
if __name__=="__main__":raise SystemExit(main())
