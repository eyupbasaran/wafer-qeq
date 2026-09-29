"""One SDK Python capability probe on a hash-bound, read-only existing object."""
import json
from pathlib import Path
import subprocess
import time
import sdk_tools_once as base
from cs_readelf_help_once import SUPPORT,replace_once

HERE=Path(__file__).resolve().parent
OBJECT='bdadb15733c04af1ab5a41c526d5018ab9f28be6a5b35d1cb61423f07234acc9'
PROBE=SUPPORT+r'''
import inspect,warnings
obj=P('/home/ubuntu/qeq-resident-pcg-outline-reduce-20260914-compile-v1/objects/pilot/bdadb15733c04af1ab5a41c526d5018ab9f28be6a5b35d1cb61423f07234acc9.o')
result=dict(status='UNSUPPORTED_SDK_DWARF',object=str(obj),object_sha256=sha(obj),
            object_bytes=obj.stat().st_size,compile_operations=0,runtime_sessions=0)
need(result['object_sha256']=='bdadb15733c04af1ab5a41c526d5018ab9f28be6a5b35d1cb61423f07234acc9','Exact object')
tools=P('/cb/toolchains/llvm/cerebras/202602052146-6014-df837627/bin')
names=sorted(p.name for p in tools.iterdir()); need(len(names)<=128,'Bounded existing bin inventory')
result['llvm_bin_names']=names
try:
    import elftools
    from elftools.elf.elffile import ELFFile
    from elftools.elf import relocation
    result['reader']=dict(version=getattr(elftools,'__version__',None),path=inspect.getfile(ELFFile),
                          sha256=sha(inspect.getfile(ELFFile)),relocation_path=relocation.__file__,
                          relocation_sha256=sha(relocation.__file__))
    signature=inspect.signature(ELFFile.get_dwarf_info)
    result['reader']['signature']=str(signature)
    need('relocate_dwarf_sections' in signature.parameters and 'follow_links' in signature.parameters,
         'Explicit relocated/no-external-links API required')
    with obj.open('rb') as handle,warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always')
        elf=ELFFile(handle)
        result.update(machine=elf.header['e_machine'],arch=elf.get_machine_arch(),elf_type=elf.header['e_type'])
        info=elf.get_dwarf_info(relocate_dwarf_sections=True,follow_links=False)
        units=[]; total=0
        def text(value):
            return value.decode('utf8','backslashreplace') if isinstance(value,bytes) else str(value)
        for cu in info.iter_CUs():
            need(len(units)<128,'Bounded CU count')
            top=cu.get_top_DIE(); lp=info.line_program_for_CU(cu)
            unit=dict(cu_offset=cu.cu_offset,cu_version=int(cu.header['version']),
                      address_size=int(cu.header['address_size']),attributes={k:
                dict(text=text(v.value),base64=base64.b64encode(v.value).decode()) if isinstance(v.value,bytes) else v.value
                for k,v in top.attributes.items() if k in ('DW_AT_name','DW_AT_comp_dir','DW_AT_producer','DW_AT_stmt_list')})
            if lp is not None:
                entries=lp.get_entries()
                need(len(entries)<=30000,'Bounded decoded entries')
                unit.update(version=int(lp.header['version']),include_directory=[text(v) for v in lp.header['include_directory']],
                            directories_base64=[base64.b64encode(v).decode() for v in lp.header['include_directory']],
                            files=[dict(name=text(f.name),name_base64=base64.b64encode(f.name).decode(),dir_index=f.dir_index)
                                   for f in lp.header['file_entry']],states=[],address_commands=[])
                for index,entry in enumerate(entries):
                    if entry.is_extended and entry.command==2:
                        unit['address_commands'].append(dict(index=index,command=entry.command,args=entry.args))
                    s=entry.state
                    if s is None: continue
                    total+=1; need(total<=30000,'Bounded line-state count')
                    unit['states'].append(dict(index=index,**{k:getattr(s,k,None) for k in
                        ('address','file','line','column','op_index','is_stmt','basic_block','end_sequence',
                         'prologue_end','epilogue_begin','isa','discriminator')}))
            units.append(unit)
        result.update(status='PASS_SDK_DWARF_DECODE',units=units,line_states=total,capture_complete=True,
                      source_bytes_attributed=False,
                      warnings=[str(w.message) for w in caught])
except Exception as exc:
    result['error']=repr(exc)
need(sha(obj)==result['object_sha256'],'Object unchanged')
print(json.dumps(result))
'''

REMOTE=replace_once(base.REMOTE,base.SUPPORT,SUPPORT)
REMOTE=replace_once(REMOTE,'\nPROBE='+repr(base.PROBE),'\nPROBE='+repr(PROBE))
REMOTE=replace_once(REMOTE,'qeq-resident-pcg-20260914-sdk-elf-tools-v1','qeq-resident-pcg-20260914-sdk-dwarf-probe-v1')
REMOTE=REMOTE.replace("f'{root}:{root}'","f'{root}:{root},{old}:{old}:ro'")
REMOTE=replace_once(REMOTE,"kind='SDK_ELF_TOOLS_HELP_ONLY'","kind='SDK_DWARF_CAPABILITY_ONLY'")
REMOTE=replace_once(REMOTE,'runtime_sessions=0,object_inputs=0)))','runtime_sessions=0,object_inputs=1)))')

def main():
    for name,source in [('probe',PROBE),('remote',REMOTE)]: compile(source,name,'exec')
    out=HERE/'sdk-dwarf-probe-v1'; out.mkdir(exist_ok=False)
    with (out/'remote-query.py').open('x',encoding='utf8') as f: f.write(REMOTE)
    with (out/'intent.json').open('x') as f:
        json.dump(dict(ssh_processes=1,container_helpers=1,object_sha256=OBJECT,compile_operations=0,
                       runtime_sessions=0,retry=False,shutdown=False,preserved_namespace_bind='read-only'),f,indent=2)
    tick=time.monotonic(); result=dict(status='FAIL_SDK_DWARF_CAPTURE',ssh_processes=1,retry=False)
    try:
        with (out/'ssh.stdout').open('xb') as stdout,(out/'ssh.stderr').open('xb') as stderr:
            r=subprocess.run(base.SSH,input=REMOTE.encode(),stdout=stdout,stderr=stderr,timeout=240)
        result['ssh_returncode']=r.returncode
        capture=json.loads((out/'ssh.stdout').read_text()); result['capture']=capture
        for label in ('stdout','stderr'):
            with (out/('container.'+label)).open('xb') as f: f.write(base.decode(capture['command'],label))
        if r.returncode or not capture['command']['passed']: raise RuntimeError('Capability capture failed; no retry')
        data=json.loads(base.decode(capture['command'],'stdout'))
        if data['object_sha256']!=OBJECT: raise RuntimeError('Wrong object')
        with (out/'dwarf-result.json').open('x') as f: json.dump(data,f,indent=2)
        result['status']='PASS_SDK_DWARF_CAPTURE'; result['decode_status']=data['status']
        result['decode_error']=data.get('error'); result['line_states']=data.get('line_states')
    except BaseException as exc: result['error']=repr(exc)
    result['transport_wall_seconds']=time.monotonic()-tick
    with (out/'result.json').open('x') as f: json.dump(result,f,indent=2)
    print(json.dumps({k:v for k,v in result.items() if k!='capture'},indent=2))
    return 0 if result['status']=='PASS_SDK_DWARF_CAPTURE' else 2

if __name__=='__main__': raise SystemExit(main())
