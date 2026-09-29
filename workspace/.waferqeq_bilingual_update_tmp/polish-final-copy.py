from pathlib import Path


root = Path(r"C:\Users\eyupa\Documents\Cerebras 2\.waferqeq_bilingual_update_tmp")

path = root / "slides-01-07.mjs"
text = path.read_text(encoding="utf-8")
mapping = {
    'rewriteAt(3, 1040, 366, "independent");': 'rewriteAt(3, 1040, 366, "own");',
    'rewriteAt(3, 1086, 432, "independent");': 'rewriteAt(3, 1086, 432, "own");',
    '"FP64 KKT oracle · fresh residual · fail-closed f32 checks"': '"FP64 KKT oracle · fresh residual · fail-closed checks"',
    '"one-PE + 105-PE CSL · atom/row ownership · host harness"': '"1-PE + 105-PE CSL · atom/row ownership"',
    '"owner-word routes · snake ablation · batching · geometry campaign"': '"owner-word route · snake · batching · geometry"',
    '"established QEq + PCG mathematics"': '"established QEq + PCG"',
    '"LAMMPS / ReaxFF-derived inputs"': '"ReaxFF-derived inputs"',
    '"CSL compiler · Fabric Simulator · memcpy/time"': '"CSL · compiler · Fabric Simulator"',
    '"existing optimized SDK allreduce"': '"optimized SDK allreduce"',
    'rewriteAt(7, 72, 552, "Contribution");': 'rewriteAt(7, 72, 552, "Boundary");',
}
for old, new in mapping.items():
    if old not in text:
        raise RuntimeError(f"Missing slide 1–7 copy target: {old}")
    text = text.replace(old, new, 1)
path.write_text(text, encoding="utf-8", newline="\n")

path = root / "slides-08-13.mjs"
text = path.read_text(encoding="utf-8")
old = 'rewriteAt(13, 920, 312, "repeated physical WSE runs\\nisolated microbenchmarks\\nlarger N + chemistry\\nalternative mappings");'
new = 'rewriteAt(13, 920, 312, "physical WSE repeats\\nisolated microbenchmarks\\nscale + mappings");'
if old not in text:
    raise RuntimeError("Missing slide 13 copy target")
text = text.replace(old, new, 1)
path.write_text(text, encoding="utf-8", newline="\n")

print("Polished slides 3, 7, and 13.")
