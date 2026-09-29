import json
from pathlib import Path


root = Path(r"C:\Users\eyupa\Documents\Cerebras 2")
records = [json.loads(line) for line in (root / ".waferqeq_bilingual_update_tmp" / "final-inspect.ndjson").read_text(encoding="utf-8").splitlines() if line]
slides = [record for record in records if record.get("kind") == "slide"]
notes = [record for record in records if record.get("kind") == "notes"]
charts = [record for record in records if record.get("kind") == "chart"]
visible = "\n".join(str(record.get("text", "")) for record in records if record.get("kind") == "textbox")

assert len(slides) == 19, len(slides)
assert len(notes) == 19, len(notes)
assert len(charts) == 4, len(charts)

for note in notes:
    text = note.get("text", "")
    assert text.startswith("TÜRKÇE\n"), note.get("slide")
    assert "\n\nENGLISH\n" in text, note.get("slide")
    assert "\n\n[Sources]\n- " in text, note.get("slide")
    assert text.index("TÜRKÇE") < text.index("ENGLISH") < text.index("[Sources]"), note.get("slide")

for marker in ("Ã", "Â", "âˆ", "â€”", "TÃ", "Ä±", "ÅŸ"):
    assert marker not in visible, marker
    assert all(marker not in note.get("text", "") for note in notes), marker

for forbidden in ("blocked", "waiting", "D0R5", "publishable", "supports / does not"):
    assert forbidden.casefold() not in visible.casefold(), forbidden

for required in (
    "WSE-3 execution model",
    "Program structure and resources",
    "Application mapping",
    "Implementation and reuse boundary",
    "Numerical validation",
    "Matched cycle measurements",
    "Whole-solve result",
    "Communication-only routing comparison",
    "Dual-RHS transfer batching",
    "Results and measurement scope",
    "1,196,301",
    "1,237,495",
    "−71.056%",
    "−16.318%",
    "−4.286%",
    "+7,869",
):
    assert required in visible, required

print(json.dumps({
    "slides": len(slides),
    "notes": len(notes),
    "charts": len(charts),
    "note_order": "TURKISH -> ENGLISH -> [Sources] on all slides",
    "encoding": "clean",
    "required_values": "present",
    "forbidden_status_language": "absent",
}, ensure_ascii=False, indent=2))
