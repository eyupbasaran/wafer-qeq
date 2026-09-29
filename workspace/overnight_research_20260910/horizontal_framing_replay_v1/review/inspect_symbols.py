"""Read-only ELF symbol inspection, bound to retrieved ELF bytes."""
import argparse
import hashlib
import json
from pathlib import Path
import struct

ROOT = Path(__file__).resolve().parents[1]


def symbol_table(data):
    assert data[:6] == b"\x7fELF\x02\x01"
    h = struct.unpack_from("<HHIQQQIHHHHHH", data, 16)
    assert h[10] == 64 and h[5] + h[10]*h[11] <= len(data)
    sections = [struct.unpack_from("<IIQQQQIIQQ", data, h[5]+h[10]*i) for i in range(h[11])]
    result = []
    for section in sections:
        if section[1] != 2:
            continue
        assert section[9] == 24 and section[4]+section[5] <= len(data)
        strings_section = sections[section[6]]
        assert strings_section[1] == 3
        assert strings_section[4]+strings_section[5] <= len(data)
        strings = data[strings_section[4]:strings_section[4]+strings_section[5]]
        for offset in range(section[4], section[4]+section[5], section[9]):
            name, info, other, index, value, size = struct.unpack_from("<IBBHQQ", data, offset)
            assert name < len(strings) and b"\0" in strings[name:]
            text = strings[name:].split(b"\0", 1)[0].decode()
            if any(text.endswith("$$"+item) for item in ("rows0", "rows1", "vals0", "vals1", "len0", "len1", "row_scratch")):
                result.append(dict(name=text, address=value, bytes=size, section_index=index,
                                   mod4=value % 4, mod16=value % 16, mod32=value % 32))
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    assert not args.output.exists()
    evidence = ROOT / "device-evidence-v1"
    manifest = json.loads((evidence / "retrieval_manifest.json").read_text())
    images = []
    for filename in ("build/bin/out_0_0.elf", "build/bin/out_1_0.elf"):
        raw = (evidence / filename).read_bytes()
        actual = {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}
        assert actual == manifest[filename]
        images.append(dict(file=filename, identity=actual, symbols=symbol_table(raw)))
    sender = {item["name"].split("$$")[-1]: item["address"] for item in images[1]["symbols"]}
    assert sender["rows0"] == 7628 and sender["rows1"] == 7676
    checks = []
    for coach, (length, offset) in enumerate(((11, 0), (12, 3), (9, 1), (7, 2))):
        buffer = 1 - coach % 2
        base = sender[f"rows{buffer}"]
        start = base + 2*offset
        checks.append(dict(coach=coach, length=length, semantic_offset=offset, buffer=buffer,
                           base_address=base, payload_start_address=start, start_mod4=start % 4,
                           payload_addresses=[start+2*i for i in range(length)],
                           boundaries16=[i for i in range(length) if (start+2*i) % 16 == 0],
                           boundaries32=[i for i in range(length) if (start+2*i) % 32 == 0]))
    result = dict(status="SYMBOL_ADDRESSES_OBSERVED", images=images, source_payloads=checks,
                  observation="Coach1 expected row index7 is address7648, a16/32-byte boundary, after start7634 (2 mod4). Coach0 starts7676 (0 mod4) and crosses7680 cleanly.",
                  limitations=["ELF byte-address symbols are observed; no undocumented transfer-block width is inferred.",
                               "A boundary alone is insufficient; the clean first coach also crosses it.",
                               "Later coaches follow corrupt headers/containment and cannot independently qualify their offsets.",
                               "Half-word start plus boundary is a hypothesis, not proof of an illegal offset, compiler or simulator fault."])
    args.output.mkdir(parents=True)
    with (args.output / "symbols.json").open("x") as handle:
        json.dump(result, handle, indent=2)
    print(json.dumps({"status": result["status"], "observation": result["observation"]}, indent=2))


if __name__ == "__main__":
    main()
