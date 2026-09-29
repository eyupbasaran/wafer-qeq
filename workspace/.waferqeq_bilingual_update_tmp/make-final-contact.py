from pathlib import Path

from PIL import Image, ImageDraw


root = Path(r"C:\Users\eyupa\Documents\Cerebras 2\.waferqeq_bilingual_update_tmp\libreoffice-render-4")
files = sorted((root / "small").glob("slide-*.jpg"))
for group_number, start in enumerate(range(0, len(files), 4), start=1):
    group = files[start : start + 4]
    sheet = Image.new("RGB", (960, 568), (238, 242, 246))
    draw = ImageDraw.Draw(sheet)
    for index, file in enumerate(group):
        image = Image.open(file).convert("RGB")
        x = (index % 2) * 480
        y = (index // 2) * 284 + 14
        sheet.paste(image, (x, y))
        draw.rectangle((x, y - 14, x + 479, y - 1), fill=(238, 242, 246))
        draw.text((x + 4, y - 13), file.stem, fill=(11, 31, 51))
    sheet.save(root / f"final-contact-{group_number:02d}.jpg", quality=72)

print(f"Wrote {(len(files) + 3) // 4} contact sheets.")
