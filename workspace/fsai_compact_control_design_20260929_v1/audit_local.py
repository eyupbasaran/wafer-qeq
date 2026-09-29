"""Generate local source call map and conservative all-buffer retention ledger."""
from datetime import datetime,timezone
import hashlib, importlib.util, json, re, sys
from derive import H,R,P,C,ident,jsave,functions

OLD_BUILD=R/'continuation_research_20260928/selective_compile_selective_v1/retrieval-v1/retrieved'
AUDIT=R/'fsai_native_compile_20260929_v2/terminal-audit-v1'
HELP=R/'continuation_research_20260914/resident_pcg_v1/memory_probe_v1/backend-hidden-help/compiler-help-v1/compiler-help.stdout'

def graph(s):
    clean=re.sub(r'//[^\n]*','',s);fn=functions(clean);rows={}
    for caller,(a,b) in fn.items():
        if caller.startswith('fsai_') or caller.startswith('factor_') or caller in ('external_completion','barrier_done'):
            calls=re.findall(r'\b(fsai_\w+)\(',clean[a:b].split('{',1)[1])
            rows[caller]={n:calls.count(n) for n in sorted(set(calls))}
    return rows

def main():
    out=H/'audit-v1';out.mkdir()
    old=(P/'source/kernel.csl').read_text();new=(C/'source/kernel.csl').read_text()
    jsave(out/'call-graph.json',dict(scope='Source callsites only; NOT emitted bytes or runtime counts',
        before=graph(old),after=graph(new),synchronous_dispatch_max_steps=3,
        async_edges=['MP_COMPLETE task -> AR STATE_DONE external_completion -> factor MP dispatch',
          'AR completion -> barrier_done -> factor AR dispatch'],
        new_tasks=0,new_global_buffers=0,new_noinline_functions=['fsai_dispatch']))
    # Historical ELF symbol inventory. All old objects retain conservative whole-
    # session storage; even if temporally inactive none is donated to the factor.
    ep=R/'fsai_native_compile_20260929_v2/elf_objects.py'
    spec=importlib.util.spec_from_file_location('e3d_elf',ep);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    history=json.loads((AUDIT/'historical-memory-context.json').read_text())
    assert ident((OLD_BUILD/'memory.json').read_bytes())['sha256']=='e820c420cdbbb60105fd4f65a1fce0ea16c5c71eae4d76e6024d209da69ac74d'
    memory=json.loads((OLD_BUILD/'memory.json').read_text());images=[]
    for row in memory['images']:
        path=OLD_BUILD/'build'/row['file'];elf=mod.ELF(path.read_bytes());objects=[]
        matches=[x for x in history['images'] if x['file']==row['file']]
        if matches: assert len(matches)==1 and ident(path.read_bytes())['sha256']==matches[0]['sha256']
        for sym in elf.symbols:
            if sym['kind']!=1 or not 0<sym['section']<len(elf.sections):continue
            sec=elf.sections[sym['section']]
            if sec[2]&2:
                objects.append(dict(name=sym['canonical'],address=sym['address'],bytes=sym['bytes'],
                    section=elf.string(elf.names,sec[0]),retention='ALL_OLD_STORAGE_RETAINED_NO_ALIAS'))
        images.append(dict(file=row['file'],sha256=ident(path.read_bytes())['sha256'],
            static_end=row['low_memory_end'],allocated_sections=row['allocated_low_sections'],objects=objects,
            object_sizes_must_not_be_summed_as_section_footprint=True))
    assert len(images)==49
    # New arrays exactly correspond to declarations; per-owner factor extents.
    payload=json.loads((C/'FACTOR_PAYLOAD.json').read_text())
    print('payload_type',type(payload).__name__,flush=True)
    factor_owners=payload['owners'] if isinstance(payload,dict) else payload
    groups={
      'fsai_status':(96,'sticky status and first error retained across four products'),
      'fsai_config':(16,'host Q1 selectors sampled at entry; never old scratch'),
      'fsai_input':(12,'immutable during MP; G-to-GT handoff only after arithmetic join'),
      'fsai_middle':(12,'G result and Q2 middle readback; retained'),
      'fsai_w':(12,'setup G^T G 1 result retained across apply'),
      'fsai_y':(12,'latest GT output retained for readback'),
      'fsai_cache':(420,'poisoned each product; immutable received operand cache for evaluate; Q1 readback before next launch'),
      'fsai_tx':(20,'sender-owned until exact callback; preserved raw packet'),
      'fsai_rx':(20,'receiver-owned until exact callback; preserved raw packet'),
      'fsai_seen':(8,'coverage across all 21 phases until next product'),
      'fsai_expected':(16,'immutable G/GT coverage masks'),
      'fsai_roles':(42,'immutable all 21 roles/peers'),
      'fsai_counts':(42,'immutable all 21 expected send/receive counts'),
      'fsai_join':(16,'owned through AR completion; overwritten only for next collective'),
      'fsai_phase_log':(504,'all four products x 21 phases x three counters retained until terminal readback'),
      'fsai_witness':(72,'both setup/apply input-middle-output triples retained across session'),
      'fsai_left':(4,'explicit scalar f32 add scratch only'),
      'fsai_right':(4,'explicit scalar multiply/add scratch only'),
      'fsai_result':(4,'explicit scalar f32 result before inspection')}
    fixed=sum(b for b,_ in groups.values());owner_rows=[]
    for o in factor_owners:
        csr={'fsai_g_bits':4*len(o['g_bits']),'fsai_g_cols':2*len(o['g_cols']),'fsai_g_ptr':8,
             'fsai_gt_bits':4*len(o['gt_bits']),'fsai_gt_cols':2*len(o['gt_cols']),'fsai_gt_ptr':8}
        assert sum(csr.values())==o['exact_CSR_bytes']
        owner_rows.append(dict(owner=o['owner'],CSR_arrays=csr,
            CSR_lifetime='immutable complete session; no coefficient/CSR reuse',
            new_declared_array_bytes=fixed+sum(csr.values())))
    assert len(owner_rows)==35 and max(x['new_declared_array_bytes'] for x in owner_rows)==1942
    # Enumerate source-visible global declarations, including pointers/DSD objects;
    # exact old retention is independently checked by tests.
    globals=[]
    for path in sorted((P/'source').rglob('*.csl')):
        s=path.read_text()
        for a,b in sorted(functions(s).values(),reverse=True):s=s[:a]+s[b:]
        for decl in re.findall(r'(?m)^var [\s\S]*?;',s):
            globals.append(dict(file=path.relative_to(P/'source').as_posix(),declaration=decl,
                retention='unchanged; conservatively live whole session; no reuse'))
    jsave(out/'buffer-ledger.json',dict(status='CONSERVATIVE_RETENTION_NOT_NEW_LINKED_FIT',
        baseline_images=images,source_global_declarations=globals,
        fixed_new_arrays={n:dict(bytes=b,lifetime=why) for n,(b,why) in groups.items()},
        fixed_new_array_bytes=fixed,owners=owner_rows,new_global_storage_added_by_E3d=0,
        old_storage_reused=0,new_buffers_removed=0,maximum_new_declared_array_bytes=1942,
        parent_max_static_endpoint=43264,unchanged_static_gate=48128,unchanged_reserve=1024,
        parent_headroom=4864,parent_plus_declared_arrays_planning_remainder=2922,
        unknown=['E3d code bytes/branch lowering/SDK code growth','frame/stack/spill/return-address storage',
                 'compiler-generated constants/pointer tables and alignment','asynchronous lifetime/callback behavior'],
        candidate_fit=None,native_execution=False,source_only=True))
    help_bytes=HELP.read_bytes();assert ident(help_bytes)['sha256']=='2eb89f857445b2cf74842ea6d985d76f7f9af6fc66dd8fffb4bf9b5bcf9a02a1'
    text=help_bytes.decode()
    for token in ('--verbose','--max-parallelism','--dump-dsr-alloc-graph'):assert token in text
    for token in ('--save-temps','--keep-temps','--emit-llvm','--link-map'):assert token not in text
    jsave(out/'compiler-diagnostics.json',dict(scope='Preserved installed help; no current VM query or compile',
        source=HELP.relative_to(R).as_posix(),source_identity=ident(help_bytes),
        recorded_driver=text.splitlines()[0],
        same_toolchain_directory_as_E3c=True,
        supported_verbose=True,documented_object_or_map_retention_switch_found=False,
        future_compiler_flags_added=['--verbose'],
        no_save_temps_or_link_map_flag_invented=True,
        temp_routing='Local historical wrapper documents host TMPDIR:/tmp bind; not a retention guarantee',
        future_retention='Preserve stdout/stderr/output tree. If no ET_REL/map survives, record zero, no blind retry.',
        live_collector='Not implemented/admitted here; separate prospectively tested harness needed before use'))
    jsave(out/'result.json',dict(status='LOCAL_CONTROL_AND_RESOURCE_DOSSIER_GENERATED',
        created_utc=datetime.now(timezone.utc).isoformat(),sources=80,changed_sources=1,
        historical_ELF_images=49,old_allocated_object_records=sum(len(r['objects']) for r in images),
        source_globals=len(globals),new_array_ceiling=1942,
        compiler_invocations=0,simulator_sessions=0,remote_VM_actions=0,
        candidate_manifest_sha256=ident((C/'manifest.json').read_bytes())['sha256']))
    print('LOCAL_AUDIT_COMPLETE')

if __name__=='__main__':main()
