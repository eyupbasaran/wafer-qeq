from pathlib import Path


replacements = {
    "slides-01-07.mjs": {
        "Program structure and communication resources": "Program structure and resources",
        "Implemented components and reused foundations": "Implementation and reuse boundary",
    },
    "slides-08-13.mjs": {
        "Whole-solve cycles and modeled word-hops": "Whole-solve result",
    },
    "slides-14-19.mjs": {
        "Appendix: source anatomy and resource assignments": "Appendix: source and resource map",
    },
}

root = Path(r"C:\Users\eyupa\Documents\Cerebras 2\.waferqeq_bilingual_update_tmp")
for name, mapping in replacements.items():
    path = root / name
    text = path.read_text(encoding="utf-8")
    for old, new in mapping.items():
        if old not in text:
            raise RuntimeError(f"Missing title in {name}: {old}")
        text = text.replace(old, new, 1)
    path.write_text(text, encoding="utf-8", newline="\n")
    print(f"Updated {name}.")
