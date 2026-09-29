from pathlib import Path


path = Path(r"C:\Users\eyupa\Documents\Cerebras 2\.waferqeq_bilingual_update_tmp\libreoffice-render-2\deck.txt")
markers = ("Ã", "Â", "âˆ", "â€”")
for number, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), start=1):
    if any(marker in line for marker in markers):
        print(f"{number}: {line}")
