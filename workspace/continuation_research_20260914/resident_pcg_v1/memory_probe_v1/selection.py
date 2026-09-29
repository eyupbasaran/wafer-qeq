"""Local-only selected-tile source generator. Never invokes a compiler/runtime.

The normal 40x25 module/memcpy/fabric context and all 1000 assignments remain.
Only 996 unselected kernel-path literals change to a compile-only stub. The
stub satisfies typed exports with explicit one-word backings; this diagnostic
grid must never execute and does not demonstrate full-workload memory fit.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re

OWNERS = (0, 41, 519, 999)
WIDTH, HEIGHT = 40, 25
FIELDS = ('memcpyParams','spmvParams','reduceParams','px','py','initialization_module',
          'ownership','nrows','ncols','local_vec_sz','max_local_nnz','max_local_nnz_cols',
          'max_local_nnz_rows','local_out_vec_sz','y_pad_start_row_idx')
PARAMS = dict(nrows=3000,ncols=3000,pcols=40,prows=25,max_local_nnz=1380,
              max_local_nnz_cols=75,max_local_nnz_rows=120,local_vec_sz=3,
              local_out_vec_sz=3,y_pad_start_row_idx=120)
KERNEL_PARAM_TYPES = dict(memcpyParams=None,spmvParams=None,reduceParams=None,
    px='u16',py='u16',ownership=None,initialization_module=None,nrows='u32',ncols='u32',
    max_local_nnz='u16',max_local_nnz_cols='u16',max_local_nnz_rows='u16',
    local_vec_sz='u16',local_out_vec_sz='u16',y_pad_start_row_idx='u16')


def need(ok, message):
    if not ok: raise ValueError(message)


def ident(value):
    return dict(bytes=len(value),sha256=hashlib.sha256(value).hexdigest())


def code_mask(text):
    """Position-preserving CSL lexical mask for comments and quoted literals."""
    masked=list(text);i=0
    while i<len(text):
        if text.startswith('//',i):
            end=text.find('\n',i)
            if end<0:end=len(text)
            for j in range(i,end):masked[j]=' '
            i=end
        elif text.startswith('/*',i):
            start=i;depth=1;i+=2
            while i<len(text) and depth:
                if text.startswith('/*',i):depth+=1;i+=2
                elif text.startswith('*/',i):depth-=1;i+=2
                else:i+=1
            need(depth==0,'unterminated block comment')
            for j in range(start,i):
                if masked[j] not in '\r\n':masked[j]=' '
        elif text[i] in ('"', "'"):
            start=i;quote=text[i];i+=1
            while i<len(text):
                if text[i]=='\\':i+=2;continue
                if text[i]==quote:i+=1;break
                i+=1
            else:raise ValueError('unterminated quoted literal')
            for j in range(start,min(i,len(text))):
                if masked[j] not in '\r\n':masked[j]=' '
        else:i+=1
    return ''.join(masked)


def remove_spans(text,spans):
    output=[];cursor=0
    for start,end in sorted(spans):
        need(cursor<=start<end<=len(text),'ordered nonoverlapping removal spans')
        output.append(text[cursor:start]);cursor=end
    output.append(text[cursor:])
    return ''.join(output)


def parse_layout(raw, expected_count, allowed_kernels=('kernel.csl',)):
    text=raw.decode('utf8');mask=code_mask(text)
    layouts=list(re.finditer(r'\blayout\s*\{',mask))
    need(len(layouts)==1,'exactly one layout scope')
    opening=mask.index('{',layouts[0].start());depth=1;start=None;spans=[];closing=None
    for i in range(opening+1,len(mask)):
        if mask[i]=='{':
            if depth==1:start=i
            depth+=1
        elif mask[i]=='}':
            depth-=1
            if depth==1:
                need(start is not None,'direct block start')
                spans.append((start,i+1));start=None
            elif depth==0:closing=i;break
            need(depth>=0,'balanced layout braces')
    need(closing is not None and depth==0,'closed layout scope')
    need(mask.count('@set_tile_code')==expected_count,'exact tile assignment call count')
    need(len(spans)==expected_count,'only expected direct owner blocks in layout')
    need(len(re.findall(r'@set_rectangle\(\s*pcols\s*,\s*prows\s*\)\s*;',mask))==1,
         'unchanged parameterized 40x25 rectangle')
    need(re.search(r'@comptime_assert\(\s*prows\s*==\s*25\s+and\s+pcols\s*==\s*40\s*\)',mask),
         'explicit full 40x25 assertion retained')
    blocks=[];seen=set()
    for start,end in spans:
        block=text[start:end];code=mask[start:end]
        need(code.count('@set_tile_code')==1,'one tile assignment in each direct owner block')
        xmatch=re.findall(r'\bconst\s+pcol_id\s*:\s*u16\s*=\s*(\d+)\s*;',code)
        ymatch=re.findall(r'\bconst\s+prow_id\s*:\s*u16\s*=\s*(\d+)\s*;',code)
        need(len(xmatch)==len(ymatch)==1,'exact constant authored owner coordinates')
        x,y=int(xmatch[0]),int(ymatch[0]);owner=WIDTH*y+x
        need(0<=x<WIDTH and 0<=y<HEIGHT and owner not in seen,'unique in-range owner')
        seen.add(owner)
        fields=re.findall(r'\.([A-Za-z_][A-Za-z0-9_]*)\s*=',code)
        need(tuple(fields)==FIELDS,'closed unchanged owner parameter field order')
        module_start=re.search(r'\.initialization_module\s*=',code)
        module=re.match(r'\.initialization_module\s*=\s*"([^"\r\n]+)"\s*,',block[module_start.start():])
        need(module is not None and module.group(1)=='matrix/pe_%04d.csl'%owner,
             'exact matrix-owner import')
        call_start=code.index('@set_tile_code')
        call=re.match(r'@set_tile_code\(\s*pcol_id\s*,\s*prow_id\s*,\s*"([^"\r\n]+)"\s*,\s*params\s*\)\s*;',
                      block[call_start:])
        need(call is not None and call.group(1) in allowed_kernels,
             'same kernel and full parameter struct tile call')
        # Each coordinate-dependent module must keep its original full-grid params.
        required=(r'memcpy\.get_params\(\s*pcol_id\s*\)',
                  r'spmv\.get_params\(\s*pcol_id\s*,\s*prow_id\s*\)',
                  r'reduce\.get_params\(\s*@as\(\s*i16\s*,\s*pcol_id\s*\)\s*,\s*@as\(\s*i16\s*,\s*prow_id\s*\)\s*\)',
                  r'owners\.get_params\(\s*pcol_id\s*,\s*prow_id\s*\)')
        need(all(re.search(pattern,code) for pattern in required),'full coordinate-dependent module context')
        blocks.append(dict(owner=owner,x=x,y=y,start=start,end=end,text=block,
                           matrix_module=module.group(1),kernel=call.group(1),
                           kernel_start=call_start+call.start(1),kernel_end=call_start+call.end(1),
                           identity=ident(block.encode('utf8'))))
    outside=remove_spans(text,spans)
    need('@set_tile_code' not in code_mask(outside),'no assignment outside owner blocks')
    return dict(text=text,blocks=blocks,owners=seen,outside=outside,
                outside_identity=ident(outside.encode('utf8')))


def select_layout(raw):
    original=parse_layout(raw,1000)
    need(original['owners']==set(range(1000)),'all 1000 original owners')
    selected=set(OWNERS)
    text=original['text']
    replacements=[(b['start']+b['kernel_start'],b['start']+b['kernel_end'])
                  for b in original['blocks'] if b['owner'] not in selected]
    for start,end in reversed(replacements):
        need(text[start:end]=='kernel.csl','exact selected replacement literal')
        text=text[:start]+'stub.csl'+text[end:]
    output=text.encode('utf8')
    parsed=parse_layout(output,1000,('kernel.csl','stub.csl'))
    need(parsed['owners']==set(range(1000)),'all 1000 coordinate assignments retained')
    need({b['owner'] for b in parsed['blocks'] if b['kernel']=='kernel.csl'}==selected,
         'exact four unchanged full-kernel owners')
    need(parsed['outside']==original['outside'],'global imports/layout scope/exports byte-for-byte unchanged')
    original_by={b['owner']:b for b in original['blocks']}
    for block in parsed['blocks']:
        if block['owner'] in selected:
            need(block['text']==original_by[block['owner']]['text'],'selected complete owner block unchanged')
        else:
            restored=(block['text'][:block['kernel_start']]+'kernel.csl'+block['text'][block['kernel_end']:])
            need(restored==original_by[block['owner']]['text'],'unselected block changed only kernel-path literal')
    report=dict(source_layout=ident(raw),output_layout=ident(output),
                original_assignments=1000,retained_assignments=1000,removed_assignments=0,
                full_kernel_assignments=4,stub_assignments=996,
                selected_owners=list(OWNERS),global_context=parsed['outside_identity'],
                selected_blocks=[{k:b[k] for k in ('owner','x','y','matrix_module','identity')}
                                 for b in parsed['blocks'] if b['owner'] in selected],
                selected_owner_blocks_identical=True,global_context_identical=True,
                unselected_parameter_blocks_identical_after_kernel_literal_restore=True,
                modification='Switch only 996 unselected kernel-path literals to stub.csl; retain every full parameter block.')
    return output,report


def make_stub(layout_raw,kernel_raw):
    layout=layout_raw.decode('utf8');mask=code_mask(layout)
    exports=[]
    for start in (m.start() for m in re.finditer(r'@export_name\s*\(',mask)):
        match=re.match(r'@export_name\(\s*"([A-Za-z_][A-Za-z0-9_]*)"\s*,\s*(?:\[\*\]\s*(u16|u32|f32)\s*,\s*true|(fn\(\)void))\s*\)\s*;',layout[start:])
        need(match is not None,'supported exact typed pointer or no-argument function export')
        exports.append(dict(name=match.group(1),element_type=match.group(2),function=bool(match.group(3))))
    need(exports and len({e['name'] for e in exports})==len(exports),'closed unique layout exports')
    need(any(e['name']=='start' and e['function'] for e in exports),'normal start export required')
    kernel=kernel_raw.decode('utf8');kmask=code_mask(kernel);declarations=[];types={}
    for match in re.finditer(r'\bparam\s+([A-Za-z_][A-Za-z0-9_]*)(?:\s*:\s*([A-Za-z_][A-Za-z0-9_]*))?\s*;',kmask):
        name=match.group(1);need(name not in types,'unique kernel parameter')
        types[name]=match.group(2);declarations.append(kernel[match.start():match.end()])
    need(types==KERNEL_PARAM_TYPES,'exact original kernel parameter names and types')
    lines=['// COMPILE-ONLY DIAGNOSTIC STUB. NEVER RUN THIS PARTIAL PROGRAM GRID.',
           '// One-word exported backings satisfy pointer types, NOT host transfer extents.',
           '// Its memory footprint is not a full-workload or full-grid fit result.']+declarations+[
           'const stub_memcpy = @import_module("<memcpy/memcpy>", memcpyParams);']
    for index,entry in enumerate(exports):
        if entry['function']:
            lines.append('fn %s() void { stub_memcpy.unblock_cmd_stream(); }'%entry['name'])
        else:
            kind=entry['element_type']
            lines.append('var stub_value_%d = @zeros([1]%s);'%(index,kind))
            lines.append('var stub_ptr_%d: [*]%s = &stub_value_%d;'%(index,kind,index))
    lines.append('comptime {')
    for index,entry in enumerate(exports):
        if entry['function']:lines.append('    @export_symbol(%s);'%entry['name'])
        else:lines.append('    @export_symbol(stub_ptr_%d, "%s");'%(index,entry['name']))
    lines.append('}')
    stub=('\n'.join(lines)+'\n').encode('utf8')
    return stub,dict(identity=ident(stub),exports=exports,kernel_parameter_types=types,
                     pointer_backing_extent_words=1,imports=['<memcpy/memcpy>'],
                     imports_matrix_spmv_or_allreduce=False,scientific_execution_forbidden=True,
                     full_workload_fit_claim=False)


def source_inventory(root):
    root=Path(root).resolve();need(root.is_dir(),'source root directory')
    records={}
    for path in sorted(root.rglob('*')):
        need(not path.is_symlink() and path.resolve().is_relative_to(root),'no linked or escaping source paths')
        if path.is_file():
            relative=path.relative_to(root).as_posix()
            records[relative]=ident(path.read_bytes())
    need('layout.csl' in records and 'kernel.csl' in records,'full layout/kernel source tree')
    expected={'matrix/pe_%04d.csl'%owner for owner in range(1000)}
    need({n for n in records if n.startswith('matrix/')}==expected,'exact full 1000 matrix module inventory')
    for name in ('hypersparse_spmv/pe.csl','hypersparse_spmv/layout.csl','ownership_layout.csl',
                 'protocol.csl','third_party/cerebras_allreduce/pe.csl','third_party/cerebras_allreduce/layout.csl'):
        need(name in records,'required unchanged module: '+name)
    return records


def inventory_identity(records):
    return ident(json.dumps(records,sort_keys=True,separators=(',',':')).encode('utf8'))


def generate(source,output,expected_source_tree_sha256=None):
    source=Path(source).resolve();output=Path(output).resolve()
    need(not output.exists(),'fresh no-clobber output namespace')
    need(not output.is_relative_to(source) and not source.is_relative_to(output),
         'source and output are separate nonnested namespaces')
    original=source_inventory(source)
    need('stub.csl' not in original,'original source has no diagnostic stub')
    original_identity=inventory_identity(original)
    if expected_source_tree_sha256 is not None:
        need(original_identity['sha256']==expected_source_tree_sha256,'expected original source-tree identity')
    layout,report=select_layout((source/'layout.csl').read_bytes())
    stub,stub_report=make_stub((source/'layout.csl').read_bytes(),(source/'kernel.csl').read_bytes())
    need(report['source_layout']==original['layout.csl'],'layout unchanged across preflight')
    output.mkdir(parents=False,exist_ok=False)
    out_source=output/'source';out_source.mkdir(exist_ok=False)
    result=dict(status='FAIL_LOCAL_SELECTED_TILE_SOURCE_TRANSFORMATION',
                source_root=str(source),source_tree=original_identity,
                selection=report,source_files=original,compiler_invoked=False,
                runtime_executed=False,compiler_acceptance_verified=False,
                equivalent_compiled_code_proven=False,compile_only_stubs_added=True,stub=stub_report,
                full_grid_workload_fit_claim=False,scientific_execution_forbidden=True,
                normal_memcpy_full_grid_context_preserved=True,
                intended_module_params=PARAMS,intended_fabric=dict(width=47,height=27,offset_x=4,offset_y=1),
                warning='Non-runnable compile-only diagnostic grid: 996 one-word-export stubs cannot execute the workload or service its collectives.')
    try:
        for name,expected in original.items():
            raw=(source/name).read_bytes()
            need(ident(raw)==expected,'source file changed during generation: '+name)
            dest=out_source/name;dest.parent.mkdir(parents=True,exist_ok=True)
            with dest.open('xb') as stream:stream.write(layout if name=='layout.csl' else raw)
        with (out_source/'stub.csl').open('xb') as stream:stream.write(stub)
        actual=source_inventory(out_source)
        need(set(actual)==set(original)|{'stub.csl'},'original complete inventory plus one explicit stub')
        changed=[name for name in original if original[name]!=actual[name]]
        need(changed==['layout.csl'],'top layout is the only changed source file')
        need(actual['layout.csl']==report['output_layout'],'exact transformed layout on disk')
        need(source_inventory(source)==original,'original source tree unchanged after generation')
        result.update(status='PASS_LOCAL_SELECTED_TILE_SOURCE_TRANSFORMATION',output_files=actual,
                      output_tree=inventory_identity(actual),changed_files=changed,
                      added_files=['stub.csl'],all_original_nonlayout_bytes_identical=True,original_source_preserved=True)
    except Exception as exc:
        result['error']=repr(exc)
    with (output/'selection.json').open('x',encoding='utf8') as stream:
        json.dump(result,stream,indent=2,allow_nan=False)
    return result


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--source',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--expected-source-tree-sha256')
    args=parser.parse_args()
    result=generate(args.source,args.output,args.expected_source_tree_sha256)
    print(json.dumps({k:result[k] for k in ('status','source_tree','output_tree','changed_files','error') if k in result},indent=2))
    return 0 if result['status'].startswith('PASS_') else 2


if __name__=='__main__':
    raise SystemExit(main())
