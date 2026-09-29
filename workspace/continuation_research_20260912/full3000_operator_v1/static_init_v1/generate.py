"""Generate two-PE public-CSL static initialization smoke, without scientific data."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
TILES = [
    dict(x=0, y=0, f32_bits=[0x3f800001, 0xc0200000, 0x80000000, 0x3eaaaaab],
         u16=[1, 257, 4095, 32768, 65535, 17],
         written_f32_bits=[0x3fc00000, 0xc0400000, 0x3e800000, 0x3f800002],
         written_u16=[41, 513, 4094, 32769, 65533, 19]),
    dict(x=1, y=0, f32_bits=[0xbf400000, 0x41200000, 0, 0x3f000001],
         u16=[3, 1025, 16383, 32767, 65534, 29],
         written_f32_bits=[0xbfa00000, 0x41400000, 0x40000001, 0xbf000000],
         written_u16=[43, 1027, 16381, 32765, 65532, 31]),
]


def render_sources():
    kernel = '''// Static initialization through ordinary CSL module constants.
param memcpy_params;
param init_module;
const sys_mod = @import_module("<memcpy/memcpy>", memcpy_params);
const init = @import_module(init_module);
var initialized_f32: [4]f32 = init.f32_data;
var initialized_u16: [6]u16 = init.u16_data;
var f32_ptr: [*]f32 = &initialized_f32;
var u16_ptr: [*]u16 = &initialized_u16;
comptime {
    @export_symbol(f32_ptr, "initialized_f32");
    @export_symbol(u16_ptr, "initialized_u16");
}
'''
    layout = '''const memcpy = @import_module("<memcpy/get_params>", .{.width = 2, .height = 1});
layout {
    @set_rectangle(2, 1);
    @set_tile_code(0, 0, "kernel.csl", .{
        .memcpy_params = memcpy.get_params(0), .init_module = "tiles/pe_0000.csl",
    });
    @set_tile_code(1, 0, "kernel.csl", .{
        .memcpy_params = memcpy.get_params(1), .init_module = "tiles/pe_0001.csl",
    });
    @export_name("initialized_f32", [*]f32, true);
    @export_name("initialized_u16", [*]u16, true);
}
'''
    files = {'kernel.csl': kernel.encode(), 'layout.csl': layout.encode()}
    for index, tile in enumerate(TILES):
        float_items = ', '.join('@bitcast(f32, @as(u32, 0x%08x))' % b for b in tile['f32_bits'])
        integer_items = ', '.join(str(v) for v in tile['u16'])
        text = '// Generated exact bits; these constants have no requested mutable storage.\n'
        text += 'const f32_data = [4]f32{' + float_items + '};\n'
        text += 'const u16_data = [6]u16{' + integer_items + '};\n'
        files[f'tiles/pe_{index:04d}.csl'] = text.encode()
    return files


def main():
    files = render_sources()
    target = HERE / 'source'
    target.mkdir(exist_ok=False)
    for name, raw in files.items():
        path = target / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as f:
            f.write(raw)
    fixture = dict(schema='public-csl-static-initialization-smoke-v1', width=2, height=1,
                   tiles=TILES, scientific_inputs=False, expected_static_bytes_per_pe=28,
                   sources={n:dict(bytes=len(v), sha256=hashlib.sha256(v).hexdigest()) for n,v in files.items()})
    with (HERE / 'fixture.json').open('x') as f:
        json.dump(fixture, f, indent=2)
    print(json.dumps(dict(status='PASS_SOURCE_GENERATION_ONLY', sources=len(files),
                         compiled=False, simulator_executed=False), indent=2))


if __name__ == '__main__':
    main()
