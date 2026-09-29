"""Recheck the recorded pre-runtime images and inventory post-runtime auxiliaries.

No executable invocation or scientific arithmetic. Generated files can carry
PT_LOAD payloads even when their section tables contain no SHF_ALLOC entries.
Revision 2 separates bounded byte inventory from unverified SDK loader semantics.
Their inventory is not a compute SRAM, placement, overlap or dynamic-stack proof.
"""
import hashlib
import json
from pathlib import Path, PurePosixPath
import struct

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


def recheck(build, recorded, expected_params, parser, expected_recorded_count=78):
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
                    "The original static-memory result covers the 78 recorded pre-runtime images only.",
                    "Generated auxiliary PT_LOAD payloads are inventoried separately, including low-address loads; absence of allocated sections does not imply absence of loaded bytes.",
                    "Auxiliary inventory asserts neither SRAM fit nor placement or runtime overwrite semantics.",
                    "PT_LOAD file/memory byte fields and their discrepancies are inventoried without validating conventional ELF loader semantics; the SDK interpretation remains unknown."])


