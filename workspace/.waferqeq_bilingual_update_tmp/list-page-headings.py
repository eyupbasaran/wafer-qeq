from pathlib import Path


path = Path(r"C:\Users\eyupa\Documents\Cerebras 2\.waferqeq_bilingual_update_tmp\libreoffice-render-3\deck.txt")
pages = path.read_text(encoding="utf-8", errors="replace").split("\f")
for index, page in enumerate(pages, start=1):
    lines = [line.strip() for line in page.splitlines() if line.strip()]
    if lines:
        print(index, " | ".join(lines[:4]))
