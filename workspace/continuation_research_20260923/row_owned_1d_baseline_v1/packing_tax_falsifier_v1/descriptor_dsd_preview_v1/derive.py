"""Generic in-memory source derivation only; no production encoding or candidate."""
import difflib,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'candidate-v1'/'source'
KERNEL_SHA='382dd4f611c0e03f88e215ee1ed7e12729eed5c778a57a0aa8a656a3089afef6'
LAYOUT_SHA='b728bc8d6d042baf08d4241abb75cee98e16987f64012691727720431e601551'

def need(v,s):
    if not v:raise ValueError(s)
def function(source,name):
    start=source.index('fn '+name+'(');at=source.index('{',start);depth=1;end=at+1
    while depth:
        depth+=(source[end]=='{')-(source[end]=='}');end+=1
    return source[start:end]
def derive():
    raw=(PARENT/'kernel.csl').read_bytes();need(hashlib.sha256(raw).hexdigest()==KERNEL_SHA,'Frozen scalar parent')
    old=raw.decode();new=old;fragment=(HERE/'descriptor_copy.csl').read_text()
    for name in ('store','scatter_own','pack_initial','scatter_packet','pack_forward'):
        new=new.replace(function(new,name)+'\n','',1)
    new=new.replace('fn finish() void',fragment+'\nfn finish() void',1)
    new=new.replace('validate_metadata(); stamp(1);','validate_metadata();\n    if (!sticky_error) { validate_descriptors(); }\n    stamp(1);',1)
    new=new.replace('status[16] = 1;','status[16] = 2;',1)
    new=new.replace('var config_ptr:', 'var descriptor_ptr: [*]u16 = &descriptor_words;\nvar descriptor_offsets_ptr: [*]u16 = &descriptor_offsets;\nvar config_ptr:',1)
    new=new.replace('@comptime_assert(cases == 14 and capacity == 1276);',
        '@comptime_assert(cases == 14 and capacity == 1276);\n    @comptime_assert(descriptor_capacity > 0 and descriptor_capacity <= 6120);',1)
    new=new.replace('@export_symbol(config_ptr,', '@export_symbol(descriptor_ptr, "descriptor_words");\n    @export_symbol(descriptor_offsets_ptr, "descriptor_offsets");\n    @export_symbol(config_ptr,',1)
    layout_raw=(PARENT/'layout.csl').read_bytes();need(hashlib.sha256(layout_raw).hexdigest()==LAYOUT_SHA,'Frozen scalar layout')
    layout=layout_raw.decode()
    layout=layout.replace('param capacity: u16;','param capacity: u16;\nparam descriptor_capacity: u16;',1)
    layout=layout.replace('.capacity = capacity });','.capacity = capacity, .descriptor_capacity = descriptor_capacity });',1)
    layout=layout.replace('@export_name("run_config",','@export_name("descriptor_words", [*]u16, true);\n    @export_name("descriptor_offsets", [*]u16, true);\n    @export_name("run_config",',1)
    return dict(kernel=new,layout=layout,diff=''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='scalar/kernel.csl',tofile='descriptor/kernel.csl')))
