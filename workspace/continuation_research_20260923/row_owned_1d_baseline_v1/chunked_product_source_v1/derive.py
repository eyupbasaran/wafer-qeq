"""Source-only chunked-product preview; no full candidate, compiler or runtime."""
import argparse
import difflib
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent / 'exact_gather_operator_v1/candidate-v1'
PARENT_SHA = 'efb3d9c02dd80f14e3493e4cf74a0d133786f7862bb4c715cf63fd81a5fb2580'
KERNEL_SHA = '81d164775a1293a672397ace31c13d08c3f1ed3672a2a9fd1d5220e5f6f3e76e'
SDK_COMMIT = '4866cf330333446cb5e529e10f36be4600d1df29'
CHUNK = 64


def need(ok, label):
    if not bool(ok):
        raise ValueError(label)


def identity(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


STATE_ANCHOR = 'const src1 = @get_dsr(dsr_src1, 2);\n'
STATE = '''
// CHUNKED-PRODUCT-PREVIEW-BEGIN
// One in-place 64-word buffer: first gathered q values, then rounded products.
// These descriptors borrow DSR2 only after exact-gather streams have retired.
const PRODUCT_CHUNK: u16 = 64;
var chunk_products = @zeros([PRODUCT_CHUNK]f32);
var chunk_products_dsd = @get_dsd(mem1d_dsd, .{ .tensor_access = |i|{PRODUCT_CHUNK} -> chunk_products[i] });
var chunk_values_dsd = @get_dsd(mem1d_dsd, .{ .tensor_access = |i|{PRODUCT_CHUNK} -> csr_values[i] });
// CHUNKED-PRODUCT-PREVIEW-END
'''

FUNCTION_ANCHOR = 'fn complete_rows() void {\n'
FUNCTION = '''// The caller provides 0 < count <= 64 within one validated CSR row.
// Multiplication is materialized separately from every subsequent addition.
fn fill_chunk_products(begin: u16, count: u16) void {
    var j: u16 = 0;
    while (j < count) : (j += 1) {
        chunk_products[j] = global_q[csr_columns[begin + j]];
    }
    chunk_products_dsd = @set_dsd_length(chunk_products_dsd, count);
    chunk_values_dsd = @set_dsd_base_addr(chunk_values_dsd, @ptrcast([*]f32, &csr_values[begin]));
    chunk_values_dsd = @set_dsd_length(chunk_values_dsd, count);
    // Scalar helpers overwrite DSR2. Restore all three views for every chunk.
    @load_to_dsr(dst, chunk_products_dsd);
    @load_to_dsr(src0, chunk_products_dsd);
    @load_to_dsr(src1, chunk_values_dsd);
    @fmuls(dst, src0, src1);
}

'''

OLD_LOOP = '''        while (k < end) : (k += 1) {
            const product: f32 = fp_mul(csr_values[k], global_q[csr_columns[k]]);
            const updated: f32 = fp_add(sum, product);
            var delta: f32 = 0.0;
            if (abs(sum) >= abs(product)) {
                delta = fp_add(fp_sub(sum, updated), product);
            } else {
                delta = fp_add(fp_sub(product, updated), sum);
            }
            correction = fp_add(correction, delta);
            sum = updated;
            status[10] += 1;
        }
'''

NEW_LOOP = '''        while (k < end) {
            var count: u16 = end - k;
            if (count > PRODUCT_CHUNK) { count = PRODUCT_CHUNK; }
            fill_chunk_products(k, count);
            var j: u16 = 0;
            while (j < count) : (j += 1) {
                const product: f32 = checked(chunk_products[j]);
                const updated: f32 = fp_add(sum, product);
                var delta: f32 = 0.0;
                if (abs(sum) >= abs(product)) {
                    delta = fp_add(fp_sub(sum, updated), product);
                } else {
                    delta = fp_add(fp_sub(product, updated), sum);
                }
                correction = fp_add(correction, delta);
                sum = updated;
                status[10] += 1;
            }
            k += count;
        }
'''


def replacements():
    return [(STATE_ANCHOR, STATE_ANCHOR + STATE),
            (FUNCTION_ANCHOR, FUNCTION + FUNCTION_ANCHOR),
            (OLD_LOOP, NEW_LOOP)]


def transform(raw):
    need(identity(raw)['sha256'] == KERNEL_SHA, 'Exact frozen standalone exact-gather kernel')
    text = raw.decode('utf-8')
    for old, new in replacements():
        need(text.count(old) == 1, 'Unique source replacement')
        text = text.replace(old, new, 1)
    result = text.encode('utf-8')
    need(reverse(result) == raw, 'Byte-reversible transformation')
    return result


def reverse(raw):
    text = raw.decode('utf-8')
    for old, new in reversed(replacements()):
        need(text.count(new) == 1, 'Unique inverse replacement')
        text = text.replace(new, old, 1)
    return text.encode('utf-8')


def inputs():
    raw = (PARENT / 'manifest.json').read_bytes()
    need(identity(raw)['sha256'] == PARENT_SHA, 'Frozen exact-gather parent manifest')
    manifest = json.loads(raw)
    need(manifest['schema'] == 'row-owned1d-exact-gather-operator-source-v1', 'Standalone parent schema')
    source = PARENT / 'source/kernel.csl'
    kernel = source.read_bytes()
    need(identity(kernel) == manifest['sources']['kernel.csl'], 'Manifest-bound parent kernel')
    need(len(manifest['sources']) == 1004, 'Complete parent inventory')
    return manifest, kernel


def preview():
    out = HERE / 'review-v1'
    need(not out.exists(), 'Fresh additive source preview only')
    manifest, parent = inputs()
    kernel = transform(parent)
    diff = ''.join(difflib.unified_diff(parent.decode().splitlines(True), kernel.decode().splitlines(True),
                    fromfile='exact_gather_operator_v1/kernel.csl', tofile='chunked_product_source_v1/kernel.csl')).encode()
    record = dict(schema='row-owned1d-chunked-products-source-preview-v1',
        status='PASS_LOCAL_SOURCE_PREVIEW_ONLY', parent_manifest_sha256=PARENT_SHA,
        parent_kernel=identity(parent), kernel=identity(kernel), source_diff=identity(diff),
        generator=identity(Path(__file__).read_bytes()), changed_source_files=['kernel.csl'],
        matrix_layout_collective_and_other_sources_untouched=1003,
        product_chunk_words=CHUNK, declared_added_product_payload_bytes=4 * CHUNK,
        extra_descriptor_code_alignment_and_stack_bytes='unknown until compiled',
        separately_rounded_products=True, forward_neumaier_association_preserved=True,
        native_arithmetic_equivalence_proven=False, compiled_fit_proven=False,
        numerical_qualification=False, performance_claimed=False,
        full_candidate_generated=False, compiler_invocations=0, runtime_sessions=0, network_connections=0,
        sdk_api_evidence=dict(commit=SDK_COMMIT, vector_multiply='benchmarks/25-pt-stencil/task.csl:402',
            dynamic_descriptors='benchmarks/spmv-hypersparse/src/allreduce2R1E/pe.csl'))
    out.mkdir()
    for name, content in [('kernel.csl', kernel), ('changes.diff', diff),
                          ('manifest.json', (json.dumps(record, indent=2) + '\n').encode())]:
        with (out / name).open('xb') as stream:
            stream.write(content)
    need((PARENT / 'source/kernel.csl').read_bytes() == parent, 'Parent remains untouched')
    print(json.dumps(record, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--preview', action='store_true', required=True)
    parser.parse_args()
    preview()
