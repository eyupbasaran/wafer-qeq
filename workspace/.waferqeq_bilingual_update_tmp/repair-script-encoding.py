from pathlib import Path


path = Path(r"C:\Users\eyupa\Documents\Cerebras 2\.waferqeq_bilingual_update_tmp\slides-08-13.mjs")
text = path.read_text(encoding="utf-8-sig")
repaired = text.encode("cp1252").decode("utf-8")
path.write_text(repaired, encoding="utf-8", newline="\n")
print(f"Repaired UTF-8 mojibake in {path.name}.")
