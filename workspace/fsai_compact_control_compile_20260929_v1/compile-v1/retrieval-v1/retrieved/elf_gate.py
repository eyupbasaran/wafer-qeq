"""Stored-image static-memory gate, with explicitly unverified placement decoding.

Standard library only. This module does not import SDK, materialize a build,
run any executable, or prove dynamic-stack safety or complete runtime coverage.
"""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import struct

LIMIT = 48 * 1024

def require(ok, message):
    if not ok:
        raise ValueError(message)

def check_params(actual, expected):
    require(isinstance(actual, dict) and isinstance(expected, dict) and expected, 'Parameter dictionaries required')
    require(set(actual) == set(expected), 'Exact parameter key set')
    require(all(isinstance(v, (int, str)) and not isinstance(v, bool) for v in actual.values()), 'Parameter scalar types')
    require({k: str(v) for k, v in actual.items()} == {k: str(v) for k, v in expected.items()}, 'Exact parameter echo')

def inspect_elf(data, name, require_compute_text=True):
    require(len(data) >= 64 and data[:6] == b'\x7fELF\x02\x01', 'ELF64 little-endian header: ' + name)
    h = struct.unpack_from('<HHIQQQIHHHHHH', data, 16)
    _, _, version, _, poff, soff, _, ehsize, psize, pcount, ssize, scount, names = h
    require(version == 1 and ehsize == 64, 'ELF header version/size')
    require(psize == 56 and pcount > 0 and poff >= 64 and poff + psize * pcount <= len(data), 'Program header bounds')
    require(ssize == 64 and scount > 0 and 0 < names < scount and soff >= 64 and soff + ssize * scount <= len(data), 'Section header bounds')
    rows = [struct.unpack_from('<IIQQQQIIQQ', data, soff + ssize * i) for i in range(scount)]
    strings_row = rows[names]
    require(strings_row[1] == 3 and strings_row[4] + strings_row[5] <= len(data), 'Section string table bounds')
    strings = data[strings_row[4]:strings_row[4] + strings_row[5]]
    low, high = [], []
    for r in rows:
        ni, typ, flags, address, offset, size, *_ = r
        require(ni < len(strings) and b'\0' in strings[ni:], 'Section name bounds')
        section_name = strings[ni:].split(b'\0', 1)[0].decode('utf-8', errors='strict')
        if typ != 8:
            require(offset + size <= len(data), 'Section payload bounds: ' + section_name)
        if flags & 2 and size:
            row = dict(name=section_name, address=address, bytes=size, type=typ)
            if address < LIMIT:
                require(address + size <= LIMIT, 'Section crosses 48KiB: ' + section_name)
                low.append(row)
            else:
                high.append(row)
    require(low, 'No allocated low-address sections')
    if require_compute_text:
        require(any(r['name'] == '.text' for r in low), 'Missing low-address compute text')
    ordered = sorted(low, key=lambda r: r['address'])
    require(all(a['address'] + a['bytes'] <= b['address'] for a, b in zip(ordered, ordered[1:])), 'Overlapping low-address sections')
    groups = {}
    for i in range(pcount):
        typ, flags, offset, vaddr, paddr, size, memsize, align = struct.unpack_from('<IIQQQQQQ', data, poff + psize * i)
        require(offset + size <= len(data), 'Program payload bounds')
        if typ == 1:
            require(size <= memsize, 'Load file bytes exceed memory bytes')
            if vaddr < LIMIT:
                require(vaddr + memsize <= LIMIT, 'Load segment crosses 48KiB')
            groups.setdefault(paddr, []).append((flags, offset, vaddr, size, memsize, align))
    require(groups, 'No PT_LOAD segments')
    templates = list(groups.values())
    return dict(file=name, sha256=hashlib.sha256(data).hexdigest(), bytes=len(data),
                allocated_low_sections=low, excluded_high_sections=high,
                low_memory_end=max(r['address'] + r['bytes'] for r in low),
                program_header_count=pcount, distinct_load_destination_tokens=len(groups),
                destination_tokens=[hex(v) for v in sorted(groups)],
                load_segments_per_token=[len(groups[k]) for k in sorted(groups)],
                identical_load_templates_per_token=all(v == templates[0] for v in templates))

def inspect_build(build, expected_params, fabric_width=None, offset_x=None, offset_y=None):
    build = Path(build)
    echo = json.loads((build / 'out.json').read_text())
    check_params(echo.get('params'), expected_params)
    paths = sorted(build.rglob('*.elf'))
    require(paths and any(p.parent == build / 'bin' for p in paths), 'No stored compute ELF images')
    require(all(not p.is_symlink() and p.resolve().is_relative_to(build.resolve()) for p in paths), 'ELFs remain within build')
    require(not {p.relative_to(build).as_posix() for p in paths} & EXTRAS, 'No generated runtime auxiliaries before runtime')
    records = [inspect_elf(p.read_bytes(), p.relative_to(build).as_posix(), p.parent == build / 'bin') for p in paths]
    compute = [r for r in records if Path(r['file']).parent.as_posix() == 'bin']
    per_image_tokens = [{int(t, 16) for t in r['destination_tokens']} for r in compute]
    tokens = set().union(*per_image_tokens)
    observations = dict(distinct_PT_LOAD_paddr_tokens=len(tokens),
                        tokens_disjoint_across_compute_images=sum(map(len, per_image_tokens)) == len(tokens),
                        identical_load_templates_within_each_compute_image=all(r['identical_load_templates_per_token'] for r in compute),
                        low40bits=sorted({hex(t & ((1 << 40) - 1)) for t in tokens}),
                        authoritative_paddr_coordinate_encoding_verified=False,
                        scope='Raw header structure is observed; p_paddr coordinate semantics remain an inference and are not a PASS requirement.')
    if fabric_width is not None:
        require(isinstance(fabric_width, int) and fabric_width > 0, 'Positive fabric width')
        coords = {((t >> 40) % fabric_width, (t >> 40) // fabric_width) for t in tokens}
        observations['candidate_decoding'] = 'linear=p_paddr>>40; x=linear%fabric_width; y=linear//fabric_width'
        observations['candidate_fabric_width'] = fabric_width
        observations['candidate_coordinates'] = [list(c) for c in sorted(coords)]
        if offset_x is not None and offset_y is not None and 'pcols' in expected_params and 'prows' in expected_params:
            expected = {(x, y) for y in range(offset_y, offset_y + int(expected_params['prows']))
                        for x in range(offset_x, offset_x + int(expected_params['pcols']))}
            observations['candidate_coordinates_equal_requested_rectangle'] = coords == expected
    return dict(status='PASS_STORED_ELF_STATIC_MEMORY_AND_PARAMETER_ECHO',
                expected_params={k: str(v) for k, v in expected_params.items()},
                stored_compute_images=len(compute), stored_all_images=len(records),
                min_low_memory_end=min(r['low_memory_end'] for r in records),
                max_low_memory_end=max(r['low_memory_end'] for r in records),
                sram_limit_bytes=LIMIT, images=records, placement_observations=observations,
                limitations=['No required image filename count: identical code images may be shared.',
                             'Non-compute I/O images may have zero-length text; allocated sections and PT_LOAD bounds are still checked.',
                             'High-address hardware/configuration sections are listed separately and excluded from low-SRAM fit.',
                             'Stack, spills, runtime materialization, routing/liveness and complete destination coverage remain unproven.',
                             'Authenticated sources/compiler receipt plus all requested PE numerical readbacks are separate required execution gates.'])


EXTRAS = frozenset(("generated/coord.elf", "generated/default.elf",
                    "generated/MEMCPY_XY_ROUTES.elf"))


def require(ok, message):
    if not ok:
        raise ValueError(message)


def inventory_auxiliary(data, name):
    require(name in EXTRAS, "Known generated auxiliary name")
    require(len(data) >= 64 and data[:6] == b"\x7fELF\x02\x01", "Auxiliary ELF64 little-endian header")
    h = struct.unpack_from("<HHIQQQIHHHHHH", data, 16)
    _, _, version, _, poff, soff, _, ehsize, psize, pcount, ssize, scount, names = h
    require(version == 1 and ehsize == 64, "Auxiliary ELF header version/size")
    require(psize == 56 and pcount > 0 and poff >= 64 and poff + psize*pcount <= len(data), "Auxiliary program header bounds")
    require(ssize == 64 and scount > 0 and 0 < names < scount and soff >= 64 and soff + ssize*scount <= len(data), "Auxiliary section header bounds")
    rows = [struct.unpack_from("<IIQQQQIIQQ", data, soff + ssize*i) for i in range(scount)]
    strings_row = rows[names]
    require(strings_row[1] == 3 and strings_row[4] + strings_row[5] <= len(data), "Auxiliary string table bounds")
    strings = data[strings_row[4]:strings_row[4]+strings_row[5]]
    sections = []
    for ni, typ, flags, address, offset, size, link, info, alignment, entrysize in rows:
        require(ni < len(strings) and b"\0" in strings[ni:], "Auxiliary section name bounds")
        section_name = strings[ni:].split(b"\0", 1)[0].decode("utf-8", errors="strict")
        require(typ == 8 or offset + size <= len(data), "Auxiliary section payload bounds")
        sections.append(dict(name=section_name, type=typ, flags=flags, address=address,
                             offset=offset, bytes=size, allocated=bool(flags & 2),
                             name_offset=ni, link=link, info=info,
                             alignment=alignment, entrysize=entrysize))
    # Section flags and program-memory lengths are descriptive here. The SDK
    # generated files are not certified as conventional ELF loader images.
    programs = []
    for i in range(pcount):
        typ, flags, offset, vaddr, paddr, size, memsize, align = struct.unpack_from("<IIQQQQQQ", data, poff + psize*i)
        require(offset + size <= len(data), "Auxiliary program payload bounds")
        programs.append(dict(index=i, type=typ, flags=flags, offset=offset,
                             virtual_address=vaddr, physical_address=paddr,
                             file_bytes=size, memory_bytes=memsize, alignment=align))
    loads = [p for p in programs if p["type"] == 1]
    return dict(file=name, bytes=len(data), sha256=hashlib.sha256(data).hexdigest(),
                ident_hex=data[:16].hex(),
                header_fields=dict(zip(("type", "machine", "version", "entry", "phoff", "shoff", "flags", "ehsize", "phentsize", "phnum", "shentsize", "shnum", "shstrndx"), h)),
                sections=sections, program_headers=programs,
                filesz_gt_memsz_program_headers=[p for p in programs if p["file_bytes"] > p["memory_bytes"]],
                loader_semantics_validated=False,
                loader_semantics_note="PT_LOAD fields are preserved, not interpreted as conventional loader semantics; any file_bytes > memory_bytes discrepancy is explicitly reported. The SDK convention is unverified.",
                allocated_section_bytes=sum(s["bytes"] for s in sections if s["allocated"]),
                load_file_bytes=sum(p["file_bytes"] for p in loads),
                load_memory_bytes=sum(p["memory_bytes"] for p in loads),
                low_address_load_segments=[p for p in loads if p["virtual_address"] < 49152],
                high_address_load_segments=[p for p in loads if p["virtual_address"] >= 49152],
                classification="post-runtime generated auxiliary; inventoried only",
                sram_fit_claim=False, placement_claim=False)


def recheck(build, recorded, expected_params):
    import sys
    parser = sys.modules[__name__]
    expected_recorded_count = recorded['stored_all_images']
    build = Path(build)
    parser.check_params(json.loads((build / "out.json").read_text())["params"], expected_params)
    require(recorded["status"] == "PASS_STORED_ELF_STATIC_MEMORY_AND_PARAMETER_ECHO", "Recorded static gate passed")
    parser.check_params(recorded["expected_params"], expected_params)
    require(recorded["sram_limit_bytes"] == parser.LIMIT == 49152, "Unchanged static SRAM bound")
    entries = recorded["images"]
    require(len(entries) == expected_recorded_count == recorded["stored_all_images"], "Exact recorded image count")
    names = []
    for e in entries:
        name = e["file"]
        p = PurePosixPath(name)
        require(isinstance(name, str) and not p.is_absolute() and ".." not in p.parts
                and "\\" not in name and ":" not in name and p.as_posix() == name,
                "Recorded canonical relative ELF path")
        names.append(name)
    require(len(names) == len(set(names)) and not set(names) & EXTRAS, "Unique pre-runtime image names")
    paths = sorted(build.rglob("*.elf"))
    actual = {p.relative_to(build).as_posix(): p for p in paths}
    require(len(actual) == len(paths) and set(actual) == set(names) | EXTRAS, "Exact pre-runtime plus three generated ELF closure")
    require(all(not p.is_symlink() and p.resolve().is_relative_to(build.resolve()) for p in paths), "ELFs remain within build")
    checked = []
    for entry in entries:
        name = entry["file"]
        # All original bounds, SHF_ALLOC, low-SRAM and PT_LOAD checks remain
        # unchanged. Equality also binds every recorded byte hash and field.
        result = parser.inspect_elf(actual[name].read_bytes(), name, PurePosixPath(name).parent.as_posix() == "bin")
        require(result == entry, "Recorded pre-runtime ELF differs: " + name)
        checked.append(result)
    require(sum(PurePosixPath(e["file"]).parent.as_posix() == "bin" for e in checked) == recorded["stored_compute_images"], "Recorded compute-image count")
    require(min(e["low_memory_end"] for e in checked) == recorded["min_low_memory_end"]
            and max(e["low_memory_end"] for e in checked) == recorded["max_low_memory_end"], "Recorded memory summary")
    auxiliaries = [inventory_auxiliary(actual[name].read_bytes(), name) for name in sorted(EXTRAS)]
    return dict(status="PASS_UNCHANGED_PRERUNTIME_ELFS_AND_GENERATED_INVENTORY",
                stored_all_images=len(checked), stored_compute_images=recorded["stored_compute_images"],
                expected_params=recorded["expected_params"],
                max_low_memory_end=recorded["max_low_memory_end"],
                total_postruntime_elf_files=len(actual), generated_auxiliaries=auxiliaries,
                limitations=recorded["limitations"] + [
                    "The original static-memory result covers only the prospectively recorded pre-runtime images.",
                    "Generated auxiliary PT_LOAD payloads are inventoried separately, including low-address loads; absence of allocated sections does not imply absence of loaded bytes.",
                    "Auxiliary inventory asserts neither SRAM fit nor placement or runtime overwrite semantics.",
                    "PT_LOAD file/memory byte fields and their discrepancies are inventoried without validating conventional ELF loader semantics; the SDK interpretation remains unknown."])






