"""Small, relocation-enabled DWARF capability probe; never decode a fallback."""
import argparse
from collections import Counter
import hashlib
import io
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PRIVATE = HERE / 'pyelftools_033'
OBJECT_SHA = '9f24b5e7fdcc598b6c9b8d2628347c547d891b4568a191f8fa4674a357f42d8b'
OBJECT = HERE.parent / ('memory_probe_v1/paired-v1/retrieved/objects/pilot/' + OBJECT_SHA + '.o')


def identity(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def capability(elf):
    """No architecture substitution, relocation skip, or external debug links."""
    result = dict(relocations_requested=True, external_links_followed=False,
                  unrelocated_fallback_attempted=False, source_bytes_attributed=False)
    try:
        dwarf = elf.get_dwarf_info(relocate_dwarf_sections=True, follow_links=False)
        result.update(status='DWARF_CONTAINER_SUPPORTED_LINE_ATTRIBUTION_PENDING',
                      debug_info_present=dwarf.debug_info_sec is not None,
                      debug_line_present=dwarf.debug_line_sec is not None)
    except Exception as exc:
        result.update(status='UNSUPPORTED_DWARF_CAPABILITY_NO_ATTRIBUTION',
                      exception_type=type(exc).__name__, exception_message=str(exc),
                      exception_repr=repr(exc))
    return result


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args(argv)
    if args.output.resolve().parent != HERE or args.output.exists():
        raise ValueError('Exclusive fresh output directly inside dwarf_attribution_v1 required')
    args.output.mkdir(exist_ok=False)
    sys.path.insert(0, str(PRIVATE))
    import elftools
    from elftools.elf.elffile import ELFFile
    from elftools.elf.relocation import RelocationSection
    if elftools.__version__ != '0.33' or not Path(elftools.__file__).resolve().is_relative_to(PRIVATE.resolve()):
        raise ValueError('Only the project-private pyelftools 0.33 is allowed')
    data = OBJECT.read_bytes()
    if identity(data)['sha256'] != OBJECT_SHA:
        raise ValueError('Preserved owner-519 object hash changed')
    elf = ELFFile(io.BytesIO(data))
    result = dict(object_file=str(OBJECT), object_identity=identity(data),
                  owner=519, owner_basis='Previously qualified exact nine-array object; exact file hash pinned here',
                  pyelftools_version=elftools.__version__, pyelftools_path=str(Path(elftools.__file__).resolve()),
                  producer=identity(Path(__file__).read_bytes()), elf_type=elf['e_type'],
                  machine=elf['e_machine'], machine_arch=elf.get_machine_arch(),
                  source_bytes_attributed=False, compiler_invoked=False, runtime_executed=False,
                  network_used=False, preserved_files_modified=False)
    result['debug_sections'] = [dict(name=s.name, bytes=s['sh_size']) for s in elf.iter_sections()
                                if s.name.startswith(('.debug', '.zdebug'))]
    metadata = []
    for section in elf.iter_sections():
        if not isinstance(section, RelocationSection):
            continue
        target = elf.get_section(section['sh_info'])
        if not target.name.startswith(('.debug', '.zdebug')):
            continue
        table = elf.get_section(section['sh_link'])
        types, samples = Counter(), []
        for rel in section.iter_relocations():
            types[str(rel['r_info_type'])] += 1
            if len(samples) < 16:
                sym = table.get_symbol(rel['r_info_sym'])
                shidx = sym['st_shndx']
                symsection = elf.get_section(shidx).name if isinstance(shidx, int) else shidx
                samples.append(dict(offset=rel['r_offset'], type=rel['r_info_type'],
                                    symbol_index=rel['r_info_sym'], symbol=sym.name,
                                    symbol_section=symsection, symbol_value=sym['st_value'],
                                    addend=rel['r_addend'] if rel.is_RELA() else None))
        metadata.append(dict(section=section.name, target=target.name, bytes=section['sh_size'],
                             relocation_count=section.num_relocations(), types=dict(types), samples=samples,
                             samples_truncated=section.num_relocations() > len(samples)))
    result['raw_debug_relocations'] = metadata
    result['capability'] = capability(elf)
    result['status'] = 'PASS_BOUNDED_CAPABILITY_DIAGNOSTIC_ONLY'
    result['limitation'] = 'A completed capability diagnostic is not successful DWARF relocation or source-line attribution.'
    with (args.output / 'result.json').open('x', encoding='utf8') as f:
        json.dump(result, f, indent=2, allow_nan=False)
    print(json.dumps({k: result[k] for k in ('status', 'owner', 'machine', 'machine_arch', 'capability')}, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
